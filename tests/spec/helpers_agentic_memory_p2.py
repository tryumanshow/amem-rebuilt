"""Stand-ins and small checks shared by the agentic_memory_p2 spec tests."""

import json
import re

import numpy as np

AXES = ("alpha", "beta", "gamma")
# Similarity with the query "alpha": 1, 2/sqrt(5), 1/sqrt(2), 1/sqrt(5), 0.
RANKED = ("m1 alpha", "m2 alpha alpha beta", "m3 alpha beta", "m4 alpha beta beta", "m5 beta")
ANALYSIS = {
    "keywords": ["kw-first", "kw-second", "kw-third"],
    "context": "A plain first description.",
    "tags": ["tag-one", "tag-two", "tag-three"],
}


class AxisEncoder:
    """Counts the axis words of a text, so a test chooses every similarity."""

    name = "axis-words"

    def encode(self, texts):
        rows = []
        for text in texts:
            words = re.findall(r"[a-z]+", text.lower())
            rows.append(np.array([words.count(axis) for axis in AXES] + [1e-3], dtype=np.float32))
        return rows


class TableEncoder:
    """Gives each text the vector of a table and records the texts it saw."""

    name = "table"

    def __init__(self, table):
        self.table = table
        self.seen = []

    def encode(self, texts):
        self.seen.extend(texts)
        return [np.array(self.table[text], dtype=np.float64) for text in texts]


def evolution(**fields):
    """A reply in the six-field form of Ps3 with the added keywords field; changes nothing."""
    reply = {
        "should_evolve": False,
        "actions": [],
        "suggested_connections": [],
        "tags_to_update": [],
        "new_context_neighborhood": [],
        "new_tags_neighborhood": [],
        "new_keywords_neighborhood": [],
    }
    return reply | fields


class Script:
    """Replies per step; a test changes them between two calls. Text is sent as it is."""

    def __init__(self):
        self.analysis = ANALYSIS
        self.link = {"suggested_connections": []}
        self.evolution = evolution()
        self.answer = {"answer": "photography"}
        self.requests = []

    def reply_text(self, request):
        self.requests.append(request)
        reply = getattr(self, request.step)
        if callable(reply):
            reply = reply(request)
        return reply if isinstance(reply, str) else json.dumps(reply)

    def steps(self):
        return [request.step for request in self.requests]

    def last(self, step):
        return [request for request in self.requests if request.step == step][-1]


def make_memory(script, neighbor_count=10, variant="full"):
    from amem.language.scripted import ScriptedModel
    from amem.memory.agentic_memory import AgenticMemory
    from amem.settings.config import MemorySettings

    settings = MemorySettings(variant=variant, neighbor_count=neighbor_count)
    return AgenticMemory(ScriptedModel(script.reply_text), AxisEncoder(), settings=settings)


def fill(memory, contents):
    """Add the contents in order and give the notes by content."""
    return {content: memory.add(content, f"day {n}") for n, content in enumerate(contents, 1)}


def by_content(memory):
    return {note.content: note for note in memory.notes}


def shown_order(prompt, contents):
    """The contents in the order the prompt shows them."""
    return sorted(contents, key=prompt.index)


def described(note):
    return note.keywords, note.tags, note.context


def flat(text):
    """One space for every run of white space, straight quotes."""
    return " ".join(text.replace("\u2019", "'").split())
