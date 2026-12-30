"""Stand-ins and reference formulas for the tests of the agentic memory, written from the paper."""

import json
import re
import zlib
from types import SimpleNamespace

import numpy as np

DIMENSION = 256


def encode_text(text):
    """Reference encoder: counts of words in buckets, so shared words mean similar vectors."""
    vector = np.zeros(DIMENSION, dtype=np.float32)
    for word in re.findall(r"[^\W_]+", text.lower()):
        vector[zlib.crc32(word.encode()) % DIMENSION] += 1.0
    return vector


def cosine(left, right):
    """Eq. 4 and Eq. 9 in double precision; 0 for a vector of length zero (our decision)."""
    left, right = np.asarray(left, dtype=np.float64), np.asarray(right, dtype=np.float64)
    size = np.linalg.norm(left) * np.linalg.norm(right)
    return float(left @ right / size) if size else 0.0


class RecordingEncoder:
    """Records every text; `encode_all` can replace the whole list of vectors."""

    name = "spec-encoder"

    def __init__(self, encode_all=None):
        self.texts = []
        self.encode_all = encode_all or (lambda texts: [encode_text(text) for text in texts])

    def encode(self, texts):
        self.texts.extend(texts)
        return self.encode_all(list(texts))


class StepModel:
    """Answers each step with a dict, or with a function that gives a dict or text."""

    def __init__(self, **replies):
        self.replies = {
            "analysis": construction,
            "link": {"suggested_connections": []},
            "evolution": evolution(),
            "answer": {"answer": "yes"},
            **replies,
        }
        self.requests = []

    def complete(self, request):
        from amem.language.contracts import ModelReply

        self.requests.append(request)
        reply = self.replies[request.step]
        reply = reply(request) if callable(reply) else reply
        return ModelReply(
            text=reply if isinstance(reply, str) else json.dumps(reply),
            model_name="spec-model",
            input_tokens=1,
            output_tokens=1,
        )

    @property
    def steps(self):
        return [request.step for request in self.requests]


def construction(request):
    """Attributes that differ from note to note: numbered by the notes stored so far."""
    n = len(request.note_ids)
    return {
        "keywords": [f"keyword{n}b", f"keyword{n}a", f"keyword{n}c"],
        "context": f"Summary number {n}.",
        "tags": [f"tag{n}b", f"tag{n}a", f"tag{n}c"],
    }


def evolution(should_evolve=False, actions=(), connections=(), tags=(), contexts=(), neighbor_tags=(), keywords=()):
    """A reply in the JSON form of Ps3, with the extra keyword field of our decision."""
    return {
        "should_evolve": should_evolve,
        "actions": list(actions),
        "suggested_connections": list(connections),
        "tags_to_update": list(tags),
        "new_context_neighborhood": list(contexts),
        "new_tags_neighborhood": [list(entry) for entry in neighbor_tags],
        "new_keywords_neighborhood": [list(entry) for entry in keywords],
    }


def link_to_all(request):
    """Connects the new note to every note stored so far."""
    return {"suggested_connections": list(request.note_ids)}


def evolve_all(request):
    """Rewrites every neighbour the same way and gives the new note new tags."""
    n = len(request.note_ids)
    return evolution(
        should_evolve=True,
        actions=["strengthen", "update_neighbor"],
        tags=["evolved own tag"],
        contexts=["Evolved context."] * n,
        neighbor_tags=[["evolved tag"]] * n,
        keywords=[["evolved keyword"]] * n,
    )


def make_memory(model=None, encoder=None, store=None, variant="full", neighbor_count=10):
    from amem.memory.agentic_memory import AgenticMemory
    from amem.settings.config import MemorySettings
    from amem.stores.note_store import InMemoryNoteStore

    return AgenticMemory(
        model=model or StepModel(),
        encoder=encoder or RecordingEncoder(),
        store=store if store is not None else InMemoryNoteStore(),
        settings=MemorySettings(variant=variant, neighbor_count=neighbor_count),
    )


def facts(note):
    """Every field of a note in a form that can be compared."""
    return (
        note.id,
        note.content,
        note.time,
        note.keywords,
        note.tags,
        note.context,
        np.asarray(note.embedding).tolist(),
        note.links,
    )


def all_facts(memory):
    return [facts(note) for note in memory.notes]


class FakeOpenAIClient:
    """Both official endpoints that take a JSON schema; records the arguments of each call."""

    def __init__(self, reply_text, finish_reason="stop", refusal=None):
        self.calls = []
        self.reply_text = reply_text
        self.finish_reason = finish_reason
        self.refusal = refusal
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create_chat))
        self.responses = SimpleNamespace(create=self._create_response)

    def _text(self, call):
        self.calls.append(call)
        return self.reply_text(call) if callable(self.reply_text) else self.reply_text

    def _create_chat(self, **call):
        message = SimpleNamespace(role="assistant", content=self._text(call), refusal=self.refusal)
        return SimpleNamespace(
            model="gpt-served",
            choices=[SimpleNamespace(index=0, message=message, finish_reason=self.finish_reason)],
            usage=SimpleNamespace(prompt_tokens=11, completion_tokens=7, total_tokens=18),
        )

    def _create_response(self, **call):
        text = self._text(call)
        cut = self.finish_reason == "length"
        part = SimpleNamespace(type="output_text", text=text)
        if self.refusal:
            part = SimpleNamespace(type="refusal", refusal=self.refusal)
        return SimpleNamespace(
            model="gpt-served",
            status="incomplete" if cut else "completed",
            incomplete_details=SimpleNamespace(reason="max_output_tokens") if cut else None,
            error=None,
            output_text=text or "",
            output=[SimpleNamespace(type="message", role="assistant", content=[part])],
            usage=SimpleNamespace(input_tokens=11, output_tokens=7, total_tokens=18),
        )


def sent_format(call):
    """The structured output part of a call: name, schema and strict, from either endpoint."""
    if "response_format" in call:
        assert call["response_format"]["type"] == "json_schema"
        return call["response_format"]["json_schema"]
    assert call["text"]["format"]["type"] == "json_schema"
    return call["text"]["format"]
