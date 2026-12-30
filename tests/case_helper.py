"""A stand-in for the helper of `answer_cases.py`: replies come from the turns of the case."""

import json
from typing import Any

from amem.language.scripted import WordHashEncoder

case: dict[str, Any] = {}


def start(new_case: dict[str, Any]) -> None:
    case.clear()
    case.update(new_case)


def complete(step: str, prompt: str, note_ids: list[str], **options: Any) -> str:
    if step == "answer":
        return json.dumps({"answer": prompt.split("memory content: ")[1].split("\n")[0]})
    reply = dict(case["turns"][len(note_ids)].get(step, {}))
    if step == "link":
        reply = {"suggested_connections": [note_ids[position] for position in reply.get("positions", [])]}
    if step == "evolution":
        reply = {"should_evolve": False, **reply}
    return json.dumps(reply)


def encode(texts: list[str]) -> list[list[float]]:
    return [vector.tolist() for vector in WordHashEncoder().encode(texts)]
