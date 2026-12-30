"""Answer a folder of cases: `python tools/answer_cases.py <cases> <out> --model <helper.py>`.

Only translates between JSON, the helper that stands for the model and the encoder, and the package.
"""

import argparse
import importlib.util
import json
from collections.abc import Callable, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

from amem.language.contracts import ModelReply, ModelRequest
from amem.memory.agentic_memory import AgenticMemory
from amem.metrics.overlap import bleu_1, f1_score, rouge_l
from amem.notes.similarity import rank_by_similarity
from amem.settings.config import retrieval_k

SCORES: dict[str, Callable[[str, str], float]] = {"f1": f1_score, "bleu_1": bleu_1, "rouge_l": rouge_l}


class HelperModel:
    """The language model of the helper."""

    def __init__(self, helper: ModuleType) -> None:
        self._helper = helper

    def complete(self, request: ModelRequest) -> ModelReply:
        text = self._helper.complete(request.step, request.prompt, list(request.note_ids))
        return ModelReply(text, "helper", 0, 0)


class HelperEncoder:
    """The text encoder of the helper."""

    name = "helper"

    def __init__(self, helper: ModuleType) -> None:
        self._helper = helper

    def encode(self, texts: Sequence[str]) -> Any:
        return self._helper.encode(list(texts))


def load_helper(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("case_helper", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"{path} is not a Python file")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper


def fill_memory(case: dict[str, Any], helper: ModuleType) -> AgenticMemory:
    memory = AgenticMemory(HelperModel(helper), HelperEncoder(helper))
    for turn in case["turns"]:
        memory.add(turn["content"], turn["time"])
    return memory


def describe_memory(case: dict[str, Any], helper: ModuleType) -> dict[str, Any]:
    memory = fill_memory(case, helper)
    positions = {note.id: position for position, note in enumerate(memory.notes)}
    links = {tuple(sorted((positions[note.id], positions[link]))) for note in memory.notes for link in note.links}
    return {
        "notes": [
            {
                "content": note.content,
                "time": note.time,
                "keywords": list(note.keywords),
                "context": note.context,
                "tags": list(note.tags),
            }
            for note in memory.notes
        ],
        "links": [list(pair) for pair in sorted(links)],
        "found": [
            sorted(positions[hit.note.id] for hit in memory.retrieve(query["text"], query["k"]))
            for query in case["queries"]
        ],
    }


def answer_case(case: dict[str, Any], helper: ModuleType) -> Any:
    helper.start(case)
    kind = case["kind"]
    if kind == "rank":
        hits = rank_by_similarity(case["query"], case["vectors"], case["k"])
        return [{"position": hit.position, "similarity": hit.similarity} for hit in hits]
    if kind in SCORES:
        return [SCORES[kind](prediction, reference) for prediction, reference in case["pairs"]]
    if kind == "k of table 8":
        return {category: retrieval_k(case["model"], category) for category in case["categories"]}
    if kind == "memory":
        return describe_memory(case, helper)
    if kind == "conversation":
        memory = fill_memory(case, helper)
        return {"answers": [memory.answer(question["text"], question["k"]).text for question in case["questions"]]}
    raise ValueError(f"unknown kind of case: {kind!r}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Answer a folder of cases with the package.")
    parser.add_argument("cases", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--model", type=Path, required=True, help="helper that stands for the model and the encoder")
    arguments = parser.parse_args()
    helper = load_helper(arguments.model)
    arguments.out.mkdir(parents=True, exist_ok=True)
    failed_names = []
    for path in sorted(arguments.cases.glob("*.json")):
        try:
            answer = answer_case(json.loads(path.read_text(encoding="utf-8")), helper)
        except Exception as error:
            print(f"{path.name}: {type(error).__name__}: {error}")
            failed_names.append(path.name)
            continue
        text = json.dumps(answer, ensure_ascii=False, indent=2)
        (arguments.out / path.name).write_text(text + "\n", encoding="utf-8")
    if failed_names:
        print(f"{len(failed_names)} cases failed: {', '.join(failed_names)}")
    return 1 if failed_names else 0


if __name__ == "__main__":
    raise SystemExit(main())
