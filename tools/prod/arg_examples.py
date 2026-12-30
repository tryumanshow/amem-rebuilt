"""One right call of every public function; the test of the arguments puts wrong values into them."""

import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from amem import AgenticMemory, InMemoryNoteStore, MemorySettings, ModelRequest, Note, SqliteNoteStore
from amem.language.replies import LinkDecision
from amem.language.scripted import ScriptedModel, WordHashEncoder
from amem.memory.official import OfficialMemory
from amem.notes.similarity import VectorIndex
from amem.providers.anthropic_model import AnthropicModel
from amem.providers.claude_code_model import ClaudeCodeModel
from amem.providers.codex_model import CodexModel
from amem.providers.litellm_model import LiteLLMModel
from amem.providers.openai_model import OpenAIModel
from amem.providers.sentence_encoder import SentenceEncoder
from amem.providers.wordnet_lexicon import WordNetLexicon

REPLIES = {
    "analysis": '{"keywords": ["music"], "context": "A talk.", "tags": ["art"]}',
    "link": '{"suggested_connections": []}',
    "evolution": '{"should_evolve": false}',
    "answer": '{"answer": "music"}',
    "query": '{"keywords": "music"}',
}


class PlainLexicon:
    """Knows no other word forms."""

    def stem(self, word: str) -> str:
        return word

    def list_synonyms(self, word: str) -> frozenset[str]:
        return frozenset()


def _model() -> ScriptedModel:
    return ScriptedModel(lambda request: REPLIES[request.step])


def _memory() -> AgenticMemory:
    memory = AgenticMemory(_model(), WordHashEncoder())
    memory.add("I play music", "Monday")
    return memory


def _official_model() -> ScriptedModel:
    lists = ("actions", "suggested_connections", "tags_to_update", "new_context_neighborhood", "new_tags_neighborhood")
    replies = REPLIES | {"evolution": json.dumps({"should_evolve": False} | {name: [] for name in lists})}
    return ScriptedModel(lambda request: replies[request.step])


def _vector() -> np.ndarray:
    return np.array([1.0, 2.0], dtype=np.float32)


def _note() -> Note:
    return Note("1", "I play music", "Monday", ("music",), ("art",), "A talk.", _vector())


def _request() -> ModelRequest:
    return ModelRequest("answer", "Which hobby?", ("1",), {"type": "object"})


def _index() -> VectorIndex:
    index = VectorIndex()
    index.append(_vector())
    return index


def _completion(**arguments: object) -> SimpleNamespace:
    message = SimpleNamespace(content=REPLIES["answer"], refusal=None)
    choice = SimpleNamespace(message=message, finish_reason="stop")
    return SimpleNamespace(choices=[choice], model="m", usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1))


def _client() -> SimpleNamespace:
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=_completion)))


def _claude_client() -> SimpleNamespace:
    usage = SimpleNamespace(input_tokens=1, cache_creation_input_tokens=0, cache_read_input_tokens=0, output_tokens=1)
    message = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="{}")], stop_reason="end_turn", usage=usage, model="m"
    )
    return SimpleNamespace(messages=SimpleNamespace(create=lambda **arguments: message))


def _command(lines: str) -> str:
    """A script in place of a command that would ask a real model."""
    path = Path(tempfile.mkdtemp()) / "command"
    path.write_text(f"#!/bin/sh\n{lines}\n")
    path.chmod(0o755)
    return str(path)


def _claude_command() -> str:
    return _command("""echo '{"structured_output": {}}'""")


def _codex_command() -> str:
    # The path of the reply is the argument before the last one.
    return _command('while [ $# -gt 2 ]; do shift; done; echo "{}" > "$1"')


def _transformer() -> SimpleNamespace:
    return SimpleNamespace(encode=lambda texts, **options: np.ones((len(texts), 2), dtype=np.float32))


def _wordnet() -> SimpleNamespace:
    return SimpleNamespace(synsets=lambda word: [])


def _path() -> Path:
    return Path(tempfile.mkdtemp()) / "memory.db"


def _commit(store: object) -> dict[str, object]:
    return {
        "self": store,
        "notes": [_note()],
        "encoder_name": "word-hash",
        "expected_revision": 0,
        "removed_ids": ["9"],
    }


def _pair() -> dict[str, object]:
    return {"prediction": "loud music", "reference": "music"}


EXAMPLES: dict[str, Callable[[], dict[str, object]]] = {
    "amem.open_memory": lambda: {
        "model": _model(),
        "encoder": WordHashEncoder(),
        "store": InMemoryNoteStore(),
        "settings": MemorySettings(),
        "fidelity": "paper",
    },
    "amem.memory.official.OfficialMemory": lambda: {
        "model": _official_model(),
        "encoder": WordHashEncoder(),
        "store": InMemoryNoteStore(),
    },
    "amem.memory.official.OfficialMemory.add": lambda: {
        "self": OfficialMemory(_official_model(), WordHashEncoder()),
        "content": "More music",
        "time": "Tuesday",
    },
    "amem.metrics.official_scores.official_rouge_2": lambda: {**_pair(), "stem": PlainLexicon().stem},
    "amem.AgenticMemory": lambda: {
        "model": _model(),
        "encoder": WordHashEncoder(),
        "store": InMemoryNoteStore(),
        "settings": MemorySettings(),
    },
    "amem.AgenticMemory.add": lambda: {"self": _memory(), "content": "More music", "time": "Tuesday"},
    "amem.AgenticMemory.answer": lambda: {"self": _memory(), "question": "Which hobby?", "k": 1},
    "amem.AgenticMemory.delete": lambda: {"self": _memory(), "note_id": "1"},
    "amem.AgenticMemory.retrieve": lambda: {"self": _memory(), "query": "music", "k": 1},
    "amem.InMemoryNoteStore.commit": lambda: _commit(InMemoryNoteStore()),
    "amem.MemorySettings": lambda: {"variant": "full", "neighbor_count": 10, "neighbor_updates": "by_position"},
    "amem.ModelReply": lambda: {"text": "{}", "model_name": "m", "input_tokens": 1, "output_tokens": 1},
    "amem.ModelRequest": lambda: {
        "step": "answer",
        "prompt": "Which hobby?",
        "note_ids": ("1",),
        "response_schema": {"type": "object"},
    },
    "amem.Note": lambda: {
        "id": "1",
        "content": "I play music",
        "time": "Monday",
        "keywords": ("music",),
        "tags": ("art",),
        "context": "A talk.",
        "embedding": _vector(),
        "links": ("2",),
    },
    "amem.Answer": lambda: {"text": "music", "retrieved": _memory().retrieve("music")},
    "amem.RetrievedNote": lambda: {"note": _note(), "similarity": 0.5, "is_linked": False},
    "amem.SqliteNoteStore": lambda: {"path": _path()},
    "amem.SqliteNoteStore.commit": lambda: _commit(SqliteNoteStore(_path())),
    "amem.retrieval_k": lambda: {"model_name": "GPT-4o", "category": "temporal"},
    "amem.demo.conversation.run_conversation": lambda: {"open_memory": _memory},
    "amem.demo.real_models.run_with_scores": lambda: {
        "model": _model(),
        "encoder": WordHashEncoder(),
        "lexicon": PlainLexicon(),
    },
    "amem.language.prompts.analysis_prompt": lambda: {"content": "I play music", "time": "Monday"},
    "amem.language.prompts.answer_prompt": lambda: {"question": "Which hobby?", "notes": [_note()]},
    "amem.language.prompts.evolution_prompt": lambda: {"note": _note(), "neighbors": [_note()]},
    "amem.language.prompts.link_prompt": lambda: {"note": _note(), "neighbors": [_note()]},
    "amem.language.prompts.render_note": lambda: {"note": _note()},
    "amem.language.replies.parse_reply": lambda: {"reply_text": REPLIES["link"], "reply_type": LinkDecision},
    "amem.language.replies.response_schema": lambda: {"reply_type": LinkDecision},
    "amem.language.scripted.ScriptedModel": lambda: {"reply_text": lambda request: "{}"},
    "amem.language.scripted.ScriptedModel.complete": lambda: {"self": _model(), "request": _request()},
    "amem.language.scripted.WordHashEncoder.encode": lambda: {"self": WordHashEncoder(), "texts": ["music"]},
    "amem.memory.agentic_memory.TokenUsage": lambda: {"calls": 1, "input_tokens": 1, "output_tokens": 1},
    "amem.metrics.meteor.meteor": lambda: {**_pair(), "lexicon": PlainLexicon()},
    "amem.metrics.overlap.bleu_1": lambda: {"prediction": "loud music", "references": ["music"]},
    "amem.metrics.overlap.corpus_bleu_1": lambda: {"predictions": ["loud music"], "references": [["music"]]},
    "amem.metrics.overlap.f1_score": _pair,
    "amem.metrics.overlap.rouge_2": _pair,
    "amem.metrics.overlap.rouge_l": lambda: {**_pair(), "beta": 1.0},
    "amem.metrics.overlap.split_words": lambda: {"text": "loud music"},
    "amem.metrics.semantic.sbert_similarity": lambda: {**_pair(), "encoder": WordHashEncoder()},
    "amem.notes.note.embedding_text": lambda: {
        "content": "I play music",
        "keywords": ["music"],
        "tags": ["art"],
        "context": "A talk.",
    },
    "amem.notes.similarity.RankedVector": lambda: {"position": 0, "similarity": 0.5},
    "amem.notes.similarity.VectorIndex.append": lambda: {"self": _index(), "vector": _vector()},
    "amem.notes.similarity.VectorIndex.replace": lambda: {"self": _index(), "position": 0, "vector": _vector()},
    "amem.notes.similarity.VectorIndex.search": lambda: {"self": _index(), "query": _vector(), "k": 1},
    "amem.notes.similarity.cosine_similarity": lambda: {"left": _vector(), "right": _vector()},
    "amem.notes.similarity.rank_by_similarity": lambda: {"query": _vector(), "vectors": [_vector()], "k": 1},
    "amem.providers.anthropic_model.AnthropicModel": lambda: {"model_name": "m", "client": _claude_client()},
    "amem.providers.anthropic_model.AnthropicModel.complete": lambda: {
        "self": AnthropicModel("m", _claude_client()),
        "request": _request(),
    },
    "amem.providers.claude_code_model.ClaudeCodeModel": lambda: {"model_name": "m", "command": "claude"},
    "amem.providers.claude_code_model.ClaudeCodeModel.complete": lambda: {
        "self": ClaudeCodeModel("m", _claude_command()),
        "request": _request(),
    },
    "amem.providers.codex_model.CodexModel": lambda: {"model_name": "m", "command": "codex"},
    "amem.providers.codex_model.CodexModel.complete": lambda: {
        "self": CodexModel("m", _codex_command()),
        "request": _request(),
    },
    "amem.providers.litellm_model.LiteLLMModel": lambda: {
        "model_name": "m",
        "completion": _completion,
        "timeout_seconds": 5.0,
        "max_retries": 0,
    },
    "amem.providers.litellm_model.LiteLLMModel.complete": lambda: {
        "self": LiteLLMModel("m", _completion),
        "request": _request(),
    },
    "amem.providers.openai_model.OpenAIModel": lambda: {"model_name": "m", "client": _client()},
    "amem.providers.openai_model.OpenAIModel.complete": lambda: {
        "self": OpenAIModel("m", _client()),
        "request": _request(),
    },
    "amem.providers.sentence_encoder.SentenceEncoder": lambda: {"name": "m", "transformer": _transformer()},
    "amem.providers.sentence_encoder.SentenceEncoder.encode": lambda: {
        "self": SentenceEncoder("m", _transformer()),
        "texts": ["music"],
    },
    "amem.providers.wordnet_lexicon.WordNetLexicon": lambda: {
        "stemmer": SimpleNamespace(stem=lambda word: word),
        "wordnet": _wordnet(),
    },
    "amem.providers.wordnet_lexicon.WordNetLexicon.list_synonyms": lambda: {
        "self": WordNetLexicon(wordnet=_wordnet()),
        "word": "music",
    },
    "amem.providers.wordnet_lexicon.WordNetLexicon.stem": lambda: {
        "self": WordNetLexicon(wordnet=_wordnet()),
        "word": "music",
    },
    "amem.stores.sqlite_store.migrate": lambda: {"path": _path(), "target_version": 1},
    "amem.stores.note_store.StoreSnapshot": lambda: {"revision": 0, "encoder_name": "", "notes": (_note(),)},
}

ACCEPTS: dict[str, str] = {
    "amem.Answer": "Only the memory makes answers; callers read them.",
    "amem.RetrievedNote": "Only the memory makes these; callers read them.",
    "amem.memory.agentic_memory.TokenUsage": "Only the memory counts its calls; callers read the numbers.",
    "amem.notes.similarity.RankedVector": "Only a search makes hits; callers read them.",
    "amem.stores.note_store.StoreSnapshot": "Only a store makes snapshots, from notes that were checked before.",
}
