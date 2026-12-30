"""A scripted conversation, an encoder over a few known words, and METEOR word lists."""

import json
from dataclasses import dataclass, field

import numpy as np

VOCABULARY = ("river", "stone", "music", "garden", "piano", "ocean")


@dataclass(frozen=True)
class Memo:
    """One interaction and the analysis the scripted model gives for it."""

    content: str
    context: str = "plain summary"
    keywords: tuple[str, ...] = ("plainword",)
    tags: tuple[str, ...] = ("plaintag",)
    time: str = "8:20 am on 14 November, 2023"


class VocabularyEncoder:
    """Counts the known words of a text, so that every similarity can be computed by hand."""

    name = "vocabulary"

    def __init__(self, events=None):
        self.events = [] if events is None else events

    def encode(self, texts):
        self.events.extend(("encode", text) for text in texts)
        return [self.vector(text) for text in texts]

    @staticmethod
    def vector(text):
        return np.array([text.lower().count(word) for word in VOCABULARY], dtype=np.float32)


def evolution(**fields):
    """An evolution reply that evolves; fields left out are empty."""
    reply = {
        "should_evolve": True,
        "actions": [],
        "suggested_connections": [],
        "tags_to_update": [],
        "new_context_neighborhood": [],
        "new_tags_neighborhood": [],
        "new_keywords_neighborhood": [],
    }
    return reply | fields


@dataclass
class Conversation:
    """Memos given to one memory in order.

    `links` and `evolutions` are keyed by the position of the new memo. A link is the position of
    an earlier memo, or a string sent as it is.
    """

    memos: list[Memo]
    links: dict = field(default_factory=dict)
    evolutions: dict = field(default_factory=dict)
    neighbor_count: int = 10
    store: object = None

    def __post_init__(self):
        from amem.language.scripted import ScriptedModel
        from amem.stores.note_store import InMemoryNoteStore

        self.events = []
        self.position = -1
        self.model = ScriptedModel(self.reply)
        self.encoder = VocabularyEncoder(self.events)
        if self.store is None:
            self.store = InMemoryNoteStore()
        self.memory = self.open()

    def open(self):
        """A memory over the store of this conversation."""
        from amem.memory.agentic_memory import AgenticMemory
        from amem.settings.config import MemorySettings

        settings = MemorySettings(variant="full", neighbor_count=self.neighbor_count)
        return AgenticMemory(self.model, self.encoder, store=self.store, settings=settings)

    def add(self, position):
        self.position = position
        memo = self.memos[position]
        return self.memory.add(memo.content, memo.time)

    def add_all(self):
        """Add every memo and return the notes the memory holds afterwards."""
        for position in range(len(self.memos)):
            self.add(position)
        return self.memory.notes

    def reply(self, request):
        self.events.append(("model", request.step))
        if request.step == "analysis":
            memo = self.memos[self.position]
            return json.dumps({"keywords": list(memo.keywords), "context": memo.context, "tags": list(memo.tags)})
        if request.step == "link":
            chosen = self.links.get(self.position, [])
            return json.dumps({"suggested_connections": as_ids(chosen, request)})
        if request.step == "evolution":
            reply = self.evolutions.get(self.position, evolution(should_evolve=False))
            connections = as_ids(reply["suggested_connections"], request)
            return json.dumps(reply | {"suggested_connections": connections})
        return json.dumps({"answer": "photography"})

    def prompts(self, step):
        return [request.prompt for request in self.model.requests if request.step == step]


def as_ids(chosen, request):
    return [request.note_ids[item] if isinstance(item, int) else item for item in chosen]


def make_store(kind, directory):
    """An empty store of one of the two kinds the package ships."""
    from amem.stores.note_store import InMemoryNoteStore
    from amem.stores.sqlite_store import SqliteNoteStore

    return InMemoryNoteStore() if kind == "process" else SqliteNoteStore(directory / "notes.db")


def attributes(note):
    """The text attributes of a note: everything but its embedding and links."""
    return (note.id, note.content, note.time, note.keywords, note.tags, note.context)


def expected_embedding(note):
    """Eq. 3 with the encoder of the conversation."""
    from amem.notes.note import embedding_text

    text = embedding_text(note.content, note.keywords, note.tags, note.context)
    return VocabularyEncoder.vector(text)


class WordTable:
    """A lexicon given as tables; a word that is not listed is its own stem and has no synonym."""

    def __init__(self, stems=None, synonyms=()):
        self.stems = stems or {}
        self.pairs = {frozenset(pair) for pair in synonyms}

    def stem(self, word):
        return self.stems.get(word, word)

    def list_synonyms(self, word):
        return frozenset(other for pair in self.pairs if word in pair for other in pair - {word})


def count_chunks(prediction, reference):
    """Chunks of two lists without repeated words: runs adjacent and in order in both."""
    places = [reference.index(word) if word in reference else None for word in prediction]
    chunks = 0
    previous = None
    for place in places:
        if place is not None and (previous is None or place != previous + 1):
            chunks += 1
        previous = place
    return chunks
