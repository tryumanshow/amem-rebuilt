"""A scripted conversation for the flow tests: replies, encoders and the notes of Appendix B.4."""

import json
import math
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

QUESTION = "Which hobby did Nora start in October 2023?"

NORA = (
    "Speaker Nora says : Emil, time for a talk! I finally bought a camera. "
    "These days photography gets me out of bed early, mostly for the scenery "
    "of the old harbor before the boats leave."
)
NORA_TIME = "8:20 am on 14 November, 2023"
NORA_ANALYSIS = {
    "keywords": ["photography", "scenery", "conversation", "sunrise", "hobby"],
    "context": "The hobby, photography, now shapes the mornings of the speaker.",
    "tags": ["hobby", "photography", "daily routine", "conversation", "leisure"],
}

EMIL = (
    "Speaker Emil says : Good morning, Nora! The spare room is quiet enough for recording. "
    "My songs now mix a cello with bright electronic drum sounds."
)
EMIL_TIME = "7:05 pm on 19 July, 2023"
EMIL_ANALYSIS = {
    "keywords": ["room", "acoustics", "strings", "electronic"],
    "context": "The speaker keeps working on new music at home.",
    "tags": ["music", "sound", "evening work"],
}

NO_EVOLUTION: dict[str, Any] = {
    "should_evolve": False,
    "actions": [],
    "suggested_connections": [],
    "tags_to_update": [],
    "new_context_neighborhood": [],
    "new_tags_neighborhood": [],
    "new_keywords_neighborhood": [],
}


def interaction(rank: int) -> str:
    """The content of the note whose similarity with the question has this rank."""
    return f"interaction {rank:03d}"


def cosine(left: Any, right: Any) -> float:
    """Eq. 4 written out, independent of the product."""
    a, b = np.asarray(left, dtype=float), np.asarray(right, dtype=float)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


class WordCountEncoder:
    """One dimension per vocabulary word, without the collisions of a hash."""

    name = "word-count"

    def __init__(self, *vocabulary: str) -> None:
        self.vocabulary = vocabulary

    def encode(self, texts: Sequence[str]) -> list[np.ndarray]:
        words = [re.findall(r"[a-z0-9]+", text.lower()) for text in texts]
        return [np.array([w.count(v) for v in self.vocabulary], dtype=np.float32) for w in words]


class RankEncoder:
    """Turns the vector away from the question by 0.01 rad per rank; `moved` comes nearest."""

    name = "rank"

    def __init__(self, moved: str = "never in a text") -> None:
        self.moved = moved

    def encode(self, texts: Sequence[str]) -> list[np.ndarray]:
        return [self._vector(text) for text in texts]

    def _vector(self, text: str) -> np.ndarray:
        found = re.search(r"interaction (\d{3})", text)
        angle = 0.01 * int(found.group(1)) if found else 0.0
        if self.moved in text:
            angle = 0.005
        return np.array([math.cos(angle), math.sin(angle)], dtype=np.float32)


class PlainLexicon:
    """Every word is its own stem; pictures and photos are synonyms."""

    def stem(self, word: str) -> str:
        return word

    def list_synonyms(self, word: str) -> frozenset[str]:
        pair = frozenset({"pictures", "photos"})
        return pair if word in pair else frozenset()


@dataclass
class Conversation:
    """Scripts the model and keeps what it was asked.

    `links` maps a content to the contents its link reply names; `evolve` gets the content being
    added and the neighbours in the order the prompt shows them.
    """

    answer: Callable[[str], str]
    analyses: dict[str, dict[str, Any]] = field(default_factory=dict)
    links: dict[str, list[str]] = field(default_factory=dict)
    evolve: Callable[[str, list[str]], dict[str, Any]] = lambda _new, _shown: NO_EVOLUTION
    ids: dict[str, str] = field(default_factory=dict)
    asked: list[tuple[str, str, str]] = field(default_factory=list)
    adding: str = ""

    def reply(self, request: Any) -> str:
        self.asked.append((request.step, self.adding, request.prompt))
        if request.step == "analysis":
            plain = {"keywords": ["talk"], "context": "A talk.", "tags": ["chat"]}
            return json.dumps(self.analyses.get(self.adding, plain))
        if request.step == "link":
            named = [self.ids[content] for content in self.links.get(self.adding, [])]
            return json.dumps({"suggested_connections": named})
        if request.step == "evolution":
            return json.dumps(self.evolve(self.adding, self.shown(request.prompt)))
        return json.dumps({"answer": self.answer(request.prompt)})

    def add(self, memory: Any, content: str, time: str = NORA_TIME) -> Any:
        self.adding = content
        note = memory.add(content, time)
        self.ids[content] = note.id
        self.adding = ""
        return note

    def shown(self, prompt: str) -> list[str]:
        """Stored contents in the prompt, in its order."""
        return sorted((c for c in self.ids if c in prompt), key=prompt.index)

    def prompts(self, step: str, adding: str = "") -> list[str]:
        return [prompt for s, content, prompt in self.asked if (s, content) == (step, adding)]


def make_memory(script: Conversation, encoder: Any, variant: str, neighbors: int, store: Any = None) -> Any:
    """A memory over the scripted model."""
    from amem.language.scripted import ScriptedModel
    from amem.memory.agentic_memory import AgenticMemory
    from amem.settings.config import MemorySettings

    settings = MemorySettings(variant=variant, neighbor_count=neighbors)
    return AgenticMemory(ScriptedModel(script.reply), encoder, store=store, settings=settings)


def contents(retrieved: Any) -> list[str]:
    """Contents of retrieved notes, in order."""
    return [hit.note.content for hit in retrieved]
