"""Runs the comparison cases through the authors' code, inside the container: /cases/*.json to /out/*.json.

Only what needs a network or a downloaded model is replaced: the client libraries, the sentence encoder and WordNet.
"""

import ast
import contextlib
import io
import json
import os
import re
import sys
import traceback
from collections.abc import Callable
from functools import partial
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, ClassVar
from unittest import mock

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

sys.path[:0] = ["/work/official", "/work/diff"]
os.environ["OPENAI_API_KEY"] = "not-a-key"

from stand_ins import (  # noqa: E402
    CATEGORIES,
    Script,
    count_words,
    describe_memory,
    describe_whole,
    neighbours_in,
    plain_prompt,
    positions_in,
)

Args = dict[str, Any]
UNKNOWN_POSITION = 99


class Encoder:
    """Stands in for SentenceTransformer and keeps every text it is given."""

    names: ClassVar[list[str]] = []
    texts: ClassVar[list[str]] = []
    table: ClassVar[dict[str, list[float]]] = {}

    def __init__(self, name: str) -> None:
        Encoder.names.append(name)

    def encode(self, texts: list[str], convert_to_tensor: bool = False) -> np.ndarray:
        Encoder.texts += texts
        if Encoder.table:
            return np.array([Encoder.table[text] for text in texts], dtype=np.float32)
        return count_words(texts)


class Client:
    """Stands in for the OpenAI client; the script of the case answers."""

    script: Script | None = None
    count_notes: Callable[[], int] = staticmethod(lambda: 0)

    def __init__(self, api_key: str) -> None:
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **call: Any) -> SimpleNamespace:
        text = Client.script.reply(
            call["messages"][-1]["content"],
            call["response_format"]["json_schema"]["schema"],
            range(Client.count_notes()),
            UNKNOWN_POSITION,
            temperature=call["temperature"],
            max_tokens=call["max_tokens"],
        )
        return as_completion(text)


def as_completion(text: str) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


def no_download(*_: Any, **__: Any) -> None:
    raise RuntimeError("needs a downloaded model")


def install(name: str, **parts: Any) -> None:
    sys.modules[name] = ModuleType(name)
    sys.modules[name].__dict__.update(parts)


install("sentence_transformers", SentenceTransformer=Encoder)
install("sentence_transformers.util", pytorch_cos_sim=cosine_similarity)
install("transformers", AutoModel=None, AutoTokenizer=None)
install("openai", OpenAI=Client)
install("litellm", completion=no_download)
install("ollama", chat=None)
install("bert_score", score=no_download)

with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    import memory_layer
    import test_advanced
    import utils


def rank(args: Args) -> Any:
    names = [f"note {i}" for i in range(len(args["vectors"]))]
    Encoder.table = {"query": args["query"], **dict(zip(names, args["vectors"], strict=True))}
    retriever = memory_layer.SimpleEmbeddingRetriever()
    if names:
        retriever.add_documents(names)
    seen: list[np.ndarray] = []

    def watched(left: Any, right: Any) -> np.ndarray:
        seen.append(cosine_similarity(left, right))
        return seen[-1]

    with mock.patch.object(memory_layer, "cosine_similarity", watched):
        found = [int(i) for i in retriever.search("query", args["k"])]
    ranked = [{"position": i, "similarity": float(seen[-1][0][i])} for i in found]
    return [hit["similarity"] for hit in ranked] if args.get("only_similarities") else ranked


def fill(system: Any, args: Args, script: Script, after_turn: Callable[[int], None] = lambda count: None) -> list[str]:
    Client.script = script
    Client.count_notes = lambda: len(system.memories)
    for count, turn in enumerate(args["turns"], 1):
        script.turn = turn
        system.add_note(turn["content"], time=turn["time"])
        after_turn(count)
    return [turn["content"] for turn in args["turns"]]


SHOWN_NOTE = re.compile(
    r"talk start time:(.*?)memory content: (.*?)memory context: (.*?)memory keywords: (.*?)memory tags: (.*)"
)


def read_shown(text: str) -> list[Args]:
    notes = []
    for line in text.splitlines():
        time, content, context, keywords, tags = SHOWN_NOTE.fullmatch(line).groups()
        notes.append(
            {
                "content": content,
                "time": time,
                "keywords": ast.literal_eval(keywords),
                "context": context,
                "tags": ast.literal_eval(tags),
            }
        )
    return notes


def build_memory(args: Args) -> Args:
    system = memory_layer.AgenticMemorySystem()
    script = Script(args)
    found: list[list[Args]] = []

    def search(count: int) -> None:
        for query in args.get("queries", []):
            if query.get("after", len(args["turns"])) == count:
                found.append(read_shown(system.find_related_memories_raw(query["text"], k=query["k"]) or ""))

    search(0)
    contents = fill(system, args, script, search)
    updates = [asked["prompt"] for asked in script.asked if asked["kind"] == "evolve"]
    notes = [
        {
            "content": note.content,
            "time": note.timestamp,
            "keywords": note.keywords,
            "context": note.context,
            "tags": note.tags,
            "links": sorted(set(note.links)),
        }
        for note in system.memories.values()
    ]
    return describe_memory(
        args,
        {
            "calls": [asked["kind"] for asked in script.asked],
            "neighbours": [neighbours_in(prompt, contents[: i + 1]) for i, prompt in enumerate(updates)],
            "notes": notes,
            "found": found,
        },
    )


def analyse(args: Args) -> Args:
    script = Script(args)
    script.turn = args
    Client.script = script
    note = memory_layer.MemoryNote(args["content"], timestamp=args["time"], llm_controller=memory_layer.LLMController())
    asked = script.asked[0]["prompt"].split("Content for analysis:")[1]
    return {
        "interaction": " ".join(asked.split()),
        "keywords": note.keywords,
        "context": note.context,
        "tags": note.tags,
    }


def embedded_text(args: Args) -> str:
    system = memory_layer.AgenticMemorySystem()
    fill(system, {"turns": [{**args, "time": "noon", "analysis": args["attributes"]}]}, Script(args))
    return Encoder.texts[-1]


def answer(args: Args) -> Args:
    agent = test_advanced.advancedMemAgent("gpt-4o-mini", "openai", args["top_k"], 0.5)
    script = Script(args)
    contents = fill(agent.memory_system, args, script)
    question = args["question"]
    category = CATEGORIES[question["category"]]
    trap = question.get("trap_answer")
    reply, prompt, context = agent.answer_question(question["text"], category, trap or question["answer"])
    asked = script.asked[-1]
    measured = {
        "answer": json.loads(reply)["answer"],
        "found": positions_in(str(context), contents),
        "prompt": plain_prompt(prompt, str(context), [trap, "Not mentioned in the conversation"] if trap else []),
        "temperature": asked["temperature"],
        "max_tokens": asked["max_tokens"],
    }
    return {name: measured[name] for name in args["show"]}


def whole(args: Args) -> Args:
    agent = test_advanced.advancedMemAgent("gpt-4o-mini", "openai", args["top_k"], 0.5)
    script = Script(dict(args))
    contents = fill(agent.memory_system, args, script)
    answers = []
    for question in args["questions"]:
        script.args["keywords"] = question  # keywords that say no more and no less than the question
        reply, _, _ = agent.answer_question(question, CATEGORIES["single_hop"], "")
        answers.append(json.loads(reply)["answer"])
    return describe_whole(script, contents, answers)


def run_defaults(*options: str) -> Args:
    """Run the authors' command up to the point where it would read the benchmark."""
    with (
        mock.patch.object(test_advanced, "evaluate_dataset") as evaluate,
        mock.patch.object(sys, "argv", ["x", *options]),
    ):
        test_advanced.main()
    _, model, _, _, backend, temperature, top_k = evaluate.call_args.args
    return {"model": model, "backend": backend, "retrieve_k": top_k, "temperature_c5": temperature}


def table_top_k(args: Args) -> dict[str, int]:
    agent = test_advanced.advancedMemAgent(**run_defaults(*(["--model", args["model"]] if "model" in args else [])))
    Client.script = Script({"keywords": "word", "answer": "word"})
    used = {}
    for name in args["categories"]:
        with mock.patch.object(agent.memory_system, "find_related_memories_raw", return_value="") as find:
            agent.answer_question("Why?", CATEGORIES[name], "Because")
        used[name] = find.call_args.kwargs["k"]
    return used


def encoder_name(args: Args) -> str:
    test_advanced.advancedMemAgent(**run_defaults())
    return Encoder.names[-1]


def local_model(args: Args) -> Args:
    calls: list[Args] = []

    def completion(**call: Any) -> SimpleNamespace:
        calls.append(call)
        return as_completion(json.dumps(args["reply"]))

    with mock.patch.object(memory_layer, "completion", completion):
        reply = memory_layer.LLMController("ollama", args["model"]).llm.get_completion(
            args["prompt"], {"type": "json_schema", "json_schema": {"name": "response", "schema": args["schema"]}}
        )
    server, model = calls[0]["model"].split("/", 1)
    return {
        "on_ollama": server == "ollama_chat",
        "model": model,
        "prompt": calls[0]["messages"][-1]["content"],
        "fields": sorted(calls[0]["response_format"]["json_schema"]["schema"]["properties"]),
        "reply": json.loads(reply),
    }


class SynonymTable:
    """Stands in for WordNet with the synonyms of the case."""

    def __init__(self, synonyms: dict[str, list[str]]) -> None:
        self.synonyms = synonyms

    def synsets(self, word: str) -> list[SimpleNamespace]:
        lemmas = [SimpleNamespace(name=lambda name=name: name) for name in self.synonyms.get(word, [])]
        return [SimpleNamespace(lemmas=lambda: lemmas)]


def score(names: dict[str, str], args: Args) -> list[Args]:
    meteor = partial(utils.meteor_score, wordnet=SynonymTable(args.get("synonyms", {})))
    rows = []
    with mock.patch.object(utils, "meteor_score", meteor):
        for prediction, reference in args["pairs"]:
            metrics = utils.calculate_metrics(prediction, reference)
            rows.append({ours: float(metrics[theirs]) for ours, theirs in names.items()})
    return rows


SCORES = {
    "f1": "f1",
    "bleu_1": "bleu1",
    "rouge_l": "rougeL_f",
    "rouge_2": "rouge2_f",
    "meteor": "meteor",
    "sbert": "sbert_similarity",
}
CALLS: dict[str, Callable[[Args], Any]] = {
    "rank": rank,
    "memory": build_memory,
    "analysis": analyse,
    "embedded_text": embedded_text,
    "answer": answer,
    "whole": whole,
    "table_top_k": table_top_k,
    "encoder_name": encoder_name,
    "local_model": local_model,
    "scores": partial(score, SCORES),
    **{name: partial(score, {name: theirs}) for name, theirs in SCORES.items()},
}


def main() -> int:
    failed = 0
    for path in sorted(Path("/cases").glob("*.json")):
        case = json.loads(path.read_text())["input"]
        Encoder.names, Encoder.texts, Encoder.table = [], [], {}
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                output = CALLS[case["call"]](case["args"])
        except Exception:
            print(path.name, traceback.format_exc(limit=-3), file=sys.stderr)
            failed += 1
            continue
        (Path("/out") / path.name).write_text(json.dumps(output, ensure_ascii=False))
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
