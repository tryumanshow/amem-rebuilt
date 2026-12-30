"""What both runners share: encoder, scripted replies and reading of prompts. No product, no official code."""

import json
import re
import zlib
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

SLOTS = 1024
CATEGORIES = {"multi_hop": 1, "temporal": 2, "open_domain": 3, "single_hop": 4, "adversarial": 5}


def count_words(texts: Sequence[str]) -> np.ndarray:
    """Embed every text as its word counts, so that texts sharing words are similar."""
    rows = np.zeros((len(texts), SLOTS), dtype=np.float32)
    for row, text in zip(rows, texts, strict=True):
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            row[zlib.crc32(word.encode()) % SLOTS] += 1
    return rows


def kind_of(schema: Mapping[str, Any]) -> str:
    """Tell from the asked form of the reply which step is asking."""
    fields = set(schema["properties"])
    if "should_evolve" in fields:
        return "evolve"
    if "suggested_connections" in fields:
        return "link"
    if "answer" in fields:
        return "answer"
    return "analysis" if "context" in fields else "keywords"


class Script:
    """Answers every model call from the case, and keeps what was asked."""

    def __init__(self, args: Mapping[str, Any]) -> None:
        self.args = args
        self.turn: Mapping[str, Any] = {}
        self.asked: list[dict[str, Any]] = []

    def reply(self, prompt: str, schema: Mapping[str, Any], names: Sequence[Any], unknown: Any, **options: Any) -> str:
        """Answer one call; ``names`` are the ids of the notes so far, ``unknown`` one that no note has."""
        kind = kind_of(schema)
        self.asked.append({"kind": kind, "prompt": prompt, **options})
        if kind in ("answer", "keywords"):
            return json.dumps({kind: self.args[kind]})
        if kind == "analysis":
            return json.dumps(self.turn["analysis"])
        update = self.turn.get("update", {})
        connections = [names[i] if i < len(names) else unknown for i in update.get("connect", [])]
        if places := update.get("connect_shown"):
            shown = re.findall(r"memory (?:index:|id: )(\S+)", prompt)
            connections = [type(unknown)(shown[place]) for place in places if place < len(shown)]
        if kind == "link":
            return json.dumps({"suggested_connections": connections})
        told = {
            "should_evolve": update.get("should_evolve", False),
            "actions": update.get("actions", []),
            "suggested_connections": connections,
            "tags_to_update": update.get("tags", []),
            "new_context_neighborhood": update.get("contexts", []),
            "new_tags_neighborhood": update.get("neighbour_tags", []),
        }
        for field in schema["properties"]:
            if field not in told and "keyword" in field:
                told[field] = update.get("neighbour_keywords", [[] for _ in told["new_tags_neighborhood"]])
        return json.dumps(told)


def positions_in(text: str, contents: Sequence[str]) -> list[int]:
    """Find which notes a text shows, in the order shown; a note shown twice counts twice.

    A content that is part of a longer one counts only where it stands alone.
    """
    if not contents:
        return []
    longest_first = sorted(contents, key=len, reverse=True)
    return [contents.index(match) for match in re.findall("|".join(map(re.escape, longest_first)), text)]


def neighbours_in(prompt: str, contents: Sequence[str]) -> list[int]:
    """Find the neighbours in a prompt about the last of the contents."""
    return [i for i in positions_in(prompt, contents) if i != len(contents) - 1]


def plain_prompt(prompt: str, context: str, choices: Sequence[str]) -> str:
    """Reduce an answer prompt to its wording: no context, single spaces, the two choices in a fixed order."""
    text = " ".join(prompt.replace(context, "<context>").split())
    if choices:
        for first, second in (choices, choices[::-1]):
            text = text.replace(f"{first} or {second}", " or ".join(sorted(choices)))
    return text


def describe_memory(args: Mapping[str, Any], measured: Mapping[str, Any]) -> dict[str, Any]:
    """Keep the parts of a memory that the case looks at."""
    kept = {name: measured[name] for name in args["show"]}
    if "notes" in kept and (fields := args.get("note_fields")):
        kept["notes"] = [{name: note[name] for name in fields} for note in kept["notes"]]
    return kept


def describe_whole(script: Script, contents: Sequence[str], answers: Sequence[str]) -> dict[str, Any]:
    """The answers of a whole conversation, the notes each one was given, and how much the model did for them."""
    asked = [asked["prompt"] for asked in script.asked if asked["kind"] == "answer"]
    work = {"model_calls": len(script.asked), "characters_read": sum(len(asked["prompt"]) for asked in script.asked)}
    work["characters_per_question"] = sum(map(len, asked)) // len(asked)
    return {"answers": list(answers), "found": [positions_in(prompt, contents) for prompt in asked], "work": work}
