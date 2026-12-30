"""Runs the comparison cases through this package: python diff/run_ours.py <cases> <out> [fidelity].

The package runs with its default settings unless a fidelity is named. Encoder and scripted model follow the rules of
run_official.py.
"""

import json
import sys
import traceback
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest import mock

import numpy as np
from nltk.stem import PorterStemmer
from stand_ins import Script, count_words, describe_memory, describe_whole, neighbours_in, plain_prompt, positions_in

from amem import AgenticMemory, open_memory
from amem.language.contracts import ModelReply, ModelRequest
from amem.language.prompts import render_note
from amem.metrics.meteor import meteor
from amem.metrics.official_scores import official_rouge_2
from amem.metrics.overlap import bleu_1, f1_score, rouge_2, rouge_l
from amem.metrics.semantic import sbert_similarity
from amem.notes.note import Note, embedding_text
from amem.notes.similarity import rank_by_similarity
from amem.providers.litellm_model import LiteLLMModel
from amem.providers.sentence_encoder import SentenceEncoder
from amem.providers.wordnet_lexicon import WordNetLexicon
from amem.settings.config import DEFAULT_K, retrieval_k

type Args = dict[str, Any]
FIDELITY = sys.argv[3] if len(sys.argv) > 3 else "paper"
UNKNOWN_POSITION = 99


class WordCounts:
    """The encoder of stand_ins behind the contract of the package."""

    name = "word-counts"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return count_words(texts)


class ScriptedModel:
    """The replies of a case behind the contract of the package."""

    def __init__(self, args: Args) -> None:
        self.script = Script(args)

    def complete(self, request: ModelRequest) -> ModelReply:
        is_official = FIDELITY == "official"
        text = self.script.reply(
            request.prompt,
            request.response_schema,
            range(len(request.note_ids)) if is_official else request.note_ids,
            UNKNOWN_POSITION if is_official else "no-such-note",
            temperature=None,
            max_tokens=None,
        )
        return ModelReply(text, "scripted", 1, 1)


def rank(args: Args) -> Any:
    found = rank_by_similarity(args["query"], args["vectors"], args["k"])
    ranked = [{"position": int(hit.position), "similarity": float(hit.similarity)} for hit in found]
    return [hit["similarity"] for hit in ranked] if args.get("only_similarities") else ranked


def fill(
    memory: AgenticMemory, args: Args, script: Script, after_turn: Callable[[int], None] = lambda count: None
) -> list[str]:
    for count, turn in enumerate(args["turns"], 1):
        script.turn = turn
        memory.add(turn["content"], turn["time"])
        after_turn(count)
    return [turn["content"] for turn in args["turns"]]


def describe_note(note: Note) -> Args:
    return {
        "content": note.content,
        "time": note.time,
        "keywords": list(note.keywords),
        "context": note.context,
        "tags": list(note.tags),
    }


def neighbours_per_turn(script: Script, contents: list[str]) -> list[list[int]]:
    """The neighbours each new note was compared with, from the first prompt that shows them."""
    shown: list[list[int]] = []
    for asked in script.asked:
        if asked["kind"] == "analysis":
            shown.append([])
        elif shown and not shown[-1]:
            shown[-1] = neighbours_in(asked["prompt"], contents[: len(shown)])
    return shown


def build_memory(args: Args) -> Args:
    model = ScriptedModel(args)
    memory = open_memory(model, WordCounts(), fidelity=FIDELITY)
    found: list[list[Args]] = []

    def search(count: int) -> None:
        for query in args.get("queries", []):
            if query.get("after", len(args["turns"])) == count:
                model.script.args = args | {"keywords": query["text"]}
                found.append([describe_note(hit.note) for hit in memory.retrieve(query["text"], query["k"])])

    search(0)
    contents = fill(memory, args, model.script, search)
    positions = {note.id: position for position, note in enumerate(memory.notes)}
    return describe_memory(
        args,
        {
            "calls": [asked["kind"].replace("evolution", "evolve") for asked in model.script.asked],
            "neighbours": neighbours_per_turn(model.script, contents),
            "notes": [{**describe_note(n), "links": sorted(positions[link] for link in n.links)} for n in memory.notes],
            "found": found,
        },
    )


def analyse(args: Args) -> Args:
    model = ScriptedModel(args)
    model.script.turn = args
    note = describe_note(open_memory(model, WordCounts(), fidelity=FIDELITY).add(args["content"], args["time"]))
    asked = model.script.asked[0]["prompt"].split("Content for analysis:")[1]
    return {"interaction": " ".join(asked.split()), **{name: note[name] for name in ("keywords", "context", "tags")}}


def embedded_text(args: Args) -> str:
    parts = args["attributes"]
    return embedding_text(args["content"], parts["keywords"], parts["tags"], parts["context"])


def answer(args: Args) -> Args:
    model = ScriptedModel(args)
    memory = open_memory(model, WordCounts(), fidelity=FIDELITY)
    contents = fill(memory, args, model.script)
    given = memory.answer(args["question"]["text"], args["top_k"])
    asked = model.script.asked[-1]
    context = "\n\n".join(render_note(hit.note) for hit in given.retrieved) or "(none)"
    measured = {
        "answer": given.text,
        "found": positions_in(context, contents),
        "prompt": plain_prompt(asked["prompt"], context, []),
        "temperature": asked["temperature"],
        "max_tokens": asked["max_tokens"],
    }
    return {name: measured[name] for name in args["show"]}


def whole(args: Args) -> Args:
    model = ScriptedModel(args)
    memory = open_memory(model, WordCounts(), fidelity=FIDELITY)
    contents = fill(memory, args, model.script)
    answers = []
    for question in args["questions"]:
        model.script.args = args | {"keywords": question}
        answers.append(memory.answer(question, args["top_k"]).text)
    return describe_whole(model.script, contents, answers)


def table_top_k(args: Args) -> dict[str, int]:
    model_name = args.get("model")
    return {name: retrieval_k(model_name, name) if model_name else DEFAULT_K for name in args["categories"]}


def encoder_name(args: Args) -> str:
    """The model that the encoder loads if its caller names none."""
    loaded: list[str] = []
    package = ModuleType("sentence_transformers")
    package.SentenceTransformer = lambda name, **_: loaded.append(name) or SimpleNamespace(encode=count_words)  # type: ignore[attr-defined]
    with mock.patch.dict(sys.modules, {package.__name__: package}):
        SentenceEncoder()
    return loaded[-1]


def local_model(args: Args) -> Args:
    calls: list[Args] = []

    def completion(**call: Any) -> SimpleNamespace:
        calls.append(call)
        message = SimpleNamespace(content=json.dumps(args["reply"]), refusal=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")])

    model = LiteLLMModel(f"ollama_chat/{args['model']}", completion)
    reply = model.complete(ModelRequest("answer", args["prompt"], (), args["schema"]))
    server, name = calls[0]["model"].split("/", 1)
    return {
        "on_ollama": server == "ollama_chat",
        "model": name,
        "prompt": calls[0]["messages"][-1]["content"],
        "fields": sorted(calls[0]["response_format"]["json_schema"]["schema"]["properties"]),
        "reply": json.loads(reply.text),
    }


def score(names: Sequence[str], args: Args) -> list[Args]:
    synonyms = args.get("synonyms", {})

    def synsets(word: str) -> list[SimpleNamespace]:
        return [SimpleNamespace(lemma_names=lambda: synonyms.get(word, []))]

    functions: dict[str, Callable[[str, str], float]] = {
        "f1": f1_score,
        "bleu_1": bleu_1,
        "rouge_l": rouge_l,
        "rouge_2": partial(official_rouge_2, stem=PorterStemmer().stem) if FIDELITY == "official" else rouge_2,
        "meteor": partial(meteor, lexicon=WordNetLexicon(wordnet=SimpleNamespace(synsets=synsets))),
        "sbert": partial(sbert_similarity, encoder=WordCounts()),
    }
    return [{name: float(functions[name](*pair)) for name in names} for pair in args["pairs"]]


SCORES = ("f1", "bleu_1", "rouge_l", "rouge_2", "meteor", "sbert")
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
    **{name: partial(score, (name,)) for name in SCORES},
}


def main(cases: Path, out: Path) -> int:
    failed = 0
    for path in sorted(cases.glob("*.json")):
        case = json.loads(path.read_text())["input"]
        try:
            output = CALLS[case["call"]](case["args"])
        except Exception:
            print(path.name, traceback.format_exc(limit=-3), file=sys.stderr)
            failed += 1
            continue
        (out / path.name).write_text(json.dumps(output, ensure_ascii=False))
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
