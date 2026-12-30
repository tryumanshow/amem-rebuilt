"""A memory whose notes sit at chosen angles, so every similarity is known by hand."""

import json
import math
import re

import numpy as np

MARK = re.compile(r"zqm\w+?zz")
NO_EVOLUTION = {
    "should_evolve": False,
    "actions": [],
    "suggested_connections": [],
    "tags_to_update": [],
    "new_context_neighborhood": [],
    "new_tags_neighborhood": [],
    "new_keywords_neighborhood": [],
}


def mark(name):
    """A word that appears in no prompt template."""
    return f"zqm{name}zz"


def find_marks(text):
    """Marked names in the order of their first appearance."""
    return list(dict.fromkeys(found[3:-2] for found in MARK.findall(text)))


def cos_deg(degrees):
    return math.cos(math.radians(degrees))


class AngleEncoder:
    """Maps the marked name in a text to a plane vector; the angle None is the zero vector."""

    name = "angles"

    def __init__(self, angles):
        self.angles = angles

    def encode(self, texts):
        return [self._encode_one(text) for text in texts]

    def _encode_one(self, text):
        angle = self.angles[find_marks(text)[0]]
        if angle is None:
            return np.zeros(2, dtype=np.float32)
        return np.array([cos_deg(angle), math.sin(math.radians(angle))], dtype=np.float32)


class World:
    """One memory with a scripted model; `links` holds the names the next new note connects to."""

    def __init__(self, angles, neighbor_count=None):
        from amem.language.scripted import ScriptedModel
        from amem.memory.agentic_memory import AgenticMemory
        from amem.settings.config import MemorySettings

        self.requests = []
        self.links = ()
        self.ids = {}
        settings = None
        if neighbor_count is not None:
            settings = MemorySettings(variant="full", neighbor_count=neighbor_count)
        self.memory = AgenticMemory(ScriptedModel(self._reply), AngleEncoder(angles), settings=settings)

    def _reply(self, request):
        self.requests.append(request)
        replies = {
            "analysis": {"keywords": ["speech"], "context": "Someone spoke.", "tags": ["talk"]},
            "link": {"suggested_connections": [self.ids[name] for name in self.links]},
            "evolution": NO_EVOLUTION,
            "answer": {"answer": "photography"},
        }
        return json.dumps(replies[request.step])

    def add(self, name, links=()):
        self.links = links
        note = self.memory.add(f"{mark(name)} spoke", "10:00 am on 1 May, 2023")
        self.ids[name] = note.id
        return note

    def add_all(self, names):
        for name in names:
            self.add(name)

    def shown_neighbors(self, name, step="link"):
        """Neighbours in the prompt of one step for the note added last, in prompt order."""
        prompts = [request.prompt for request in self.requests if request.step == step]
        own = [prompt for prompt in prompts if mark(name) in prompt]
        return [found for found in find_marks(own[-1]) if found != name] if own else []

    def retrieve(self, name, **kwargs):
        return self.memory.retrieve(f"{mark(name)} ?", **kwargs)


def names_of(retrieved):
    return [find_marks(hit.note.content)[0] for hit in retrieved]
