"""Shared stand-ins for the spec tests of package agentic_memory_p4."""

import json
import re

import numpy as np

AXES = ("music", "photo", "food", "sport")
ANALYSIS = {
    "keywords": ["kappa", "sigma", "omega"],
    "context": "fresh context sentence",
    "tags": ["tagone", "tagtwo", "tagthree"],
}
NO_EVOLUTION = {
    "should_evolve": False,
    "actions": [],
    "suggested_connections": [],
    "tags_to_update": [],
    "new_context_neighborhood": [],
    "new_tags_neighborhood": [],
    "new_keywords_neighborhood": [],
}


class AxisEncoder:
    """One axis per word of AXES, the value is the count of that word."""

    name = "axis-words"

    def __init__(self):
        self.seen = []

    def encode(self, texts):
        self.seen.extend(texts)
        words = [re.findall(r"[a-z]+", text.lower()) for text in texts]
        return [np.array([row.count(axis) for axis in AXES], dtype=np.float32) for row in words]


def squash(text):
    """Drop what the PDF extraction changes: white space, curly quotes, doubled braces."""
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("{{", "{").replace("}}", "}")
    return re.sub(r"\s+", "", text)


def scripted_model(analysis=None, link=(), evolution=None, answer="an answer"):
    """A model with one reply per step; a callable gets the request."""
    from amem.language.scripted import ScriptedModel

    def reply(request):
        if request.step == "analysis":
            return json.dumps(analysis or ANALYSIS)
        if request.step == "link":
            chosen = link(request) if callable(link) else link
            return json.dumps({"suggested_connections": list(chosen)})
        if request.step == "evolution":
            changes = evolution(request) if callable(evolution) else evolution
            return json.dumps({**NO_EVOLUTION, **(changes or {})})
        return json.dumps({"answer": answer})

    return ScriptedModel(reply)


def make_note(name, vector=(1, 0, 0, 0), links=(), **fields):
    """A stored note whose texts all carry its name."""
    from amem.notes.note import Note

    values = {
        "id": f"id-{name}",
        "content": f"{name} content",
        "time": f"{name} time",
        "keywords": (f"{name}-key", f"{name}-word"),
        "tags": (f"{name}-tag", f"{name}-label"),
        "context": f"{name} context",
        "embedding": np.array(vector, dtype=np.float32),
        "links": tuple(f"id-{other}" for other in links),
    }
    return Note(**{**values, **fields})


def make_memory(model, notes=(), neighbor_count=10, variant="full"):
    """A memory over a store that already holds the notes; gives memory, store and encoder."""
    from amem.memory.agentic_memory import AgenticMemory
    from amem.settings.config import MemorySettings
    from amem.stores.note_store import InMemoryNoteStore

    encoder = AxisEncoder()
    store = InMemoryNoteStore()
    if notes:
        store.commit(list(notes), encoder.name, 0)
    settings = MemorySettings(variant=variant, neighbor_count=neighbor_count)
    return AgenticMemory(model, encoder, store, settings), store, encoder


def prompt_of(model, step):
    """The prompt of the only request of a step."""
    prompts = [request.prompt for request in model.requests if request.step == step]
    assert len(prompts) == 1, f"{len(prompts)} calls of step {step}"
    return prompts[0]


def note_by_id(notes, note_id):
    """The note with this id."""
    return next(note for note in notes if note.id == note_id)
