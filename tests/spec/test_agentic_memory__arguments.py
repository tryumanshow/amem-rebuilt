"""form:library: every public function names the argument it refuses."""

from importlib import import_module

import numpy as np
import pytest
from helpers_agentic_memory import FakeOpenAIClient, RecordingEncoder, StepModel, all_facts, encode_text, make_memory

NAN = float("nan")
INF = float("inf")


def a_note(note_id="1"):
    from amem.notes.note import Note

    return Note(
        id=note_id,
        content="A walk.",
        time="noon",
        keywords=("walk",),
        tags=("leisure",),
        context="A walk at noon.",
        embedding=encode_text("walk"),
        links=(),
    )


class Words:
    """A word resource without synonyms; also stands in for the stemmer and the WordNet reader."""

    def stem(self, word):
        return word

    def list_synonyms(self, word):
        return frozenset()

    def synsets(self, word):
        return []


def refuses(function, argument, **arguments):
    """The error is the one for wrong arguments and its text holds the name of the argument."""
    with pytest.raises((TypeError, ValueError), match=rf"\b{argument}\b"):
        function(**arguments)


def valid_arguments():
    """Accepted arguments of each function; a test replaces one of them."""
    note, texts = a_note(), {"prediction": "a walk", "reference": "a long walk"}
    return {
        "settings.config:retrieval_k": {"model_name": "gpt-4o", "category": "temporal"},
        "settings.config:MemorySettings": {"variant": "full", "neighbor_count": 10},
        "notes.note:embedding_text": {"content": "c", "keywords": ["k"], "tags": ["t"], "context": "x"},
        "notes.similarity:cosine_similarity": {"left": [1.0, 0.0], "right": [1.0, 1.0]},
        "notes.similarity:rank_by_similarity": {"query": [1.0, 0.0], "vectors": [[1.0, 1.0]], "k": 1},
        "language.prompts:render_note": {"note": note},
        "language.prompts:analysis_prompt": {"content": "c", "time": "noon"},
        "language.prompts:link_prompt": {"note": note, "neighbors": [note]},
        "language.prompts:evolution_prompt": {"note": note, "neighbors": [note]},
        "language.prompts:answer_prompt": {"question": "q", "notes": [note]},
        "language.replies:response_schema": {"reply_type": None},
        "language.scripted:ScriptedModel": {"reply_text": lambda request: "{}"},
        "providers.openai_model:OpenAIModel": {"model_name": "gpt-4o", "client": FakeOpenAIClient("{}")},
        "providers.litellm_model:LiteLLMModel": {"model_name": "ollama/qwen", "completion": lambda **call: None},
        "metrics.overlap:split_words": {"text": "a walk"},
        "metrics.overlap:f1_score": texts,
        "metrics.overlap:bleu_1": {"prediction": "a walk", "references": ["a long walk"]},
        "metrics.overlap:rouge_l": {**texts, "beta": 1.0},
        "metrics.overlap:rouge_2": texts,
        "metrics.meteor:meteor": {**texts, "lexicon": Words()},
        "metrics.semantic:sbert_similarity": {**texts, "encoder": RecordingEncoder()},
    }


@pytest.mark.parametrize(
    ("target", "argument", "wrong"),
    [
        ("settings.config:retrieval_k", "model_name", 4),
        ("settings.config:retrieval_k", "category", None),
        ("settings.config:MemorySettings", "variant", "no such variant"),
        ("settings.config:MemorySettings", "variant", None),
        ("settings.config:MemorySettings", "neighbor_count", 0),
        ("settings.config:MemorySettings", "neighbor_count", -1),
        ("settings.config:MemorySettings", "neighbor_count", 2.5),
        ("settings.config:MemorySettings", "neighbor_count", "10"),
        ("notes.note:embedding_text", "content", None),
        ("notes.note:embedding_text", "keywords", "one string"),
        ("notes.note:embedding_text", "keywords", [1]),
        ("notes.note:embedding_text", "tags", "one string"),
        ("notes.note:embedding_text", "tags", [None]),
        ("notes.note:embedding_text", "context", 3),
        ("notes.similarity:cosine_similarity", "left", [NAN, 1.0]),
        ("notes.similarity:cosine_similarity", "left", [[1.0, 0.0]]),
        ("notes.similarity:cosine_similarity", "right", [INF, 1.0]),
        ("notes.similarity:cosine_similarity", "right", [1.0, 2.0, 3.0]),
        ("notes.similarity:cosine_similarity", "right", "text"),
        ("notes.similarity:rank_by_similarity", "query", [NAN, 1.0]),
        ("notes.similarity:rank_by_similarity", "query", [[1.0, 0.0]]),
        ("notes.similarity:rank_by_similarity", "vectors", [[1.0, 2.0, 3.0]]),
        ("notes.similarity:rank_by_similarity", "vectors", [[NAN, 1.0]]),
        ("notes.similarity:rank_by_similarity", "k", 0),
        ("notes.similarity:rank_by_similarity", "k", -1),
        ("notes.similarity:rank_by_similarity", "k", 1.5),
        ("language.prompts:render_note", "note", "text"),
        ("language.prompts:analysis_prompt", "content", None),
        ("language.prompts:analysis_prompt", "time", 12),
        ("language.prompts:link_prompt", "note", "text"),
        ("language.prompts:link_prompt", "neighbors", ["text"]),
        ("language.prompts:evolution_prompt", "note", "text"),
        ("language.prompts:evolution_prompt", "neighbors", ["text"]),
        ("language.prompts:answer_prompt", "question", None),
        ("language.prompts:answer_prompt", "notes", ["text"]),
        ("language.replies:response_schema", "reply_type", dict),
        ("language.scripted:ScriptedModel", "reply_text", "text"),
        ("providers.openai_model:OpenAIModel", "model_name", 4),
        ("providers.openai_model:OpenAIModel", "model_name", ""),
        ("providers.litellm_model:LiteLLMModel", "model_name", 4),
        ("providers.litellm_model:LiteLLMModel", "model_name", ""),
        ("providers.litellm_model:LiteLLMModel", "completion", "text"),
        ("metrics.overlap:split_words", "text", None),
        ("metrics.overlap:f1_score", "prediction", None),
        ("metrics.overlap:f1_score", "reference", 5),
        ("metrics.overlap:bleu_1", "prediction", None),
        ("metrics.overlap:bleu_1", "references", 5),
        ("metrics.overlap:bleu_1", "references", []),
        ("metrics.overlap:bleu_1", "references", [None]),
        ("metrics.overlap:rouge_l", "prediction", None),
        ("metrics.overlap:rouge_l", "reference", None),
        ("metrics.overlap:rouge_l", "beta", -1.0),
        ("metrics.overlap:rouge_l", "beta", NAN),
        ("metrics.overlap:rouge_l", "beta", "1"),
        ("metrics.overlap:rouge_2", "prediction", None),
        ("metrics.overlap:rouge_2", "reference", None),
        ("metrics.meteor:meteor", "prediction", None),
        ("metrics.meteor:meteor", "reference", None),
        ("metrics.meteor:meteor", "lexicon", "text"),
        ("metrics.semantic:sbert_similarity", "prediction", None),
        ("metrics.semantic:sbert_similarity", "reference", None),
        ("metrics.semantic:sbert_similarity", "encoder", "text"),
    ],
)
def test_function_names_the_wrong_argument(target, argument, wrong):
    """form:library "reject arguments of the wrong type, shape or range": the error names it."""
    module, name = target.split(":")
    function = getattr(import_module(f"amem.{module}"), name)
    refuses(function, argument, **{**valid_arguments()[target], argument: wrong})


@pytest.mark.parametrize(
    ("argument", "wrong"),
    [("model", object()), ("encoder", object()), ("store", "notes.db"), ("settings", {"variant": "full"})],
)
def test_memory_refuses_wrong_parts(argument, wrong):
    """form:library "a clear error that names the argument, instead of failing deep inside" later."""
    from amem.memory.agentic_memory import AgenticMemory

    refuses(AgenticMemory, argument, **{"model": StepModel(), "encoder": RecordingEncoder(), argument: wrong})


@pytest.mark.parametrize(
    ("method", "arguments", "argument"),
    [
        ("add", {"content": None, "time": "noon"}, "content"),
        ("add", {"content": ["a", "b"], "time": "noon"}, "content"),
        ("add", {"content": "A walk.", "time": None}, "time"),
        ("add", {"content": "A walk.", "time": 1700000000}, "time"),
        ("retrieve", {"query": None, "k": 1}, "query"),
        ("retrieve", {"query": ["walk"], "k": 1}, "query"),
        ("retrieve", {"query": "walk", "k": 0}, "k"),
        ("retrieve", {"query": "walk", "k": -1}, "k"),
        ("retrieve", {"query": "walk", "k": 1.5}, "k"),
        ("retrieve", {"query": "walk", "k": "1"}, "k"),
        ("answer", {"question": None, "k": 1}, "question"),
        ("answer", {"question": "Where?", "k": 0}, "k"),
        ("answer", {"question": "Where?", "k": 1.5}, "k"),
    ],
)
def test_memory_refuses_before_it_does_anything(method, arguments, argument):
    """form:library "instead of failing deep inside or returning a wrong result": no call, no change."""
    model, encoder = StepModel(), RecordingEncoder()
    memory = make_memory(model, encoder)
    memory.add("A walk.", "noon")
    before = all_facts(memory)
    model.requests.clear()
    encoder.texts.clear()
    refuses(getattr(memory, method), argument, **arguments)
    assert (model.requests, encoder.texts) == ([], [])
    assert all_facts(memory) == before


@pytest.mark.parametrize(
    ("method", "arguments", "argument"),
    [
        ("append", {"vector": np.array([NAN, 1.0], dtype=np.float32)}, "vector"),
        ("append", {"vector": np.ones(3, dtype=np.float32)}, "vector"),
        ("append", {"vector": np.ones((1, 2), dtype=np.float32)}, "vector"),
        ("replace", {"position": 1, "vector": np.ones(2, dtype=np.float32)}, "position"),
        ("replace", {"position": -1, "vector": np.ones(2, dtype=np.float32)}, "position"),
        ("replace", {"position": 0, "vector": np.ones(3, dtype=np.float32)}, "vector"),
        ("search", {"query": [1.0, 0.0, 0.0], "k": 1}, "query"),
        ("search", {"query": [NAN, 0.0], "k": 1}, "query"),
        ("search", {"query": [1.0, 0.0], "k": 0}, "k"),
        ("search", {"query": [1.0, 0.0], "k": 1.5}, "k"),
    ],
)
def test_index_refuses_and_stays_as_it_was(method, arguments, argument):
    """form:library "arguments of the wrong type, shape or range": the index holds one 2-d vector."""
    from amem.notes.similarity import VectorIndex

    index = VectorIndex()
    index.append(np.array([1.0, 0.0], dtype=np.float32))
    refuses(getattr(index, method), argument, **arguments)
    assert len(index) == 1
    hit = index.search([1.0, 0.0], 1)[0]
    assert (hit.position, hit.similarity) == (0, pytest.approx(1.0))


@pytest.mark.parametrize("kind", ["process", "file"])
@pytest.mark.parametrize(
    ("argument", "wrong"),
    [
        ("notes", ["text"]),
        ("notes", None),
        ("encoder_name", None),
        ("expected_revision", "0"),
        ("expected_revision", -1),
    ],
)
def test_store_refuses_and_stays_empty(kind, argument, wrong, tmp_path):
    """form:library "arguments of the wrong type, shape or range" of a commit; nothing is written."""
    from amem.stores.note_store import InMemoryNoteStore
    from amem.stores.sqlite_store import SqliteNoteStore

    store = InMemoryNoteStore() if kind == "process" else SqliteNoteStore(tmp_path / "notes.db")
    valid = {"notes": [a_note()], "encoder_name": "spec-encoder", "expected_revision": 0}
    refuses(store.commit, argument, **{**valid, argument: wrong})
    assert store.load_revision() == 0
    assert store.load_snapshot().notes == ()


def test_file_store_refuses_a_wrong_path_and_version(tmp_path):
    """form:library "a clear error that names the argument" for the two arguments of the file store."""
    from amem.stores.sqlite_store import SCHEMA_VERSION, SqliteNoteStore, migrate

    refuses(SqliteNoteStore, "path", path=5)
    refuses(migrate, "path", path=None)
    for version in (-1, SCHEMA_VERSION + 1, "1"):
        refuses(migrate, "target_version", path=tmp_path / "notes.db", target_version=version)


@pytest.mark.parametrize("provider", ["scripted", "openai", "litellm"])
def test_models_refuse_what_is_not_a_request(provider):
    """form:library "a clear error that names the argument": a bare prompt is not a request."""
    from amem.language.scripted import ScriptedModel
    from amem.providers.litellm_model import LiteLLMModel
    from amem.providers.openai_model import OpenAIModel

    client = FakeOpenAIClient("{}")
    completions = []
    model = {
        "scripted": lambda: ScriptedModel(lambda request: "{}"),
        "openai": lambda: OpenAIModel("gpt-4o", client=client),
        "litellm": lambda: LiteLLMModel("ollama/qwen", completion=lambda **call: completions.append(call)),
    }[provider]()
    refuses(model.complete, "request", request="a prompt")
    assert (client.calls, completions) == ([], [])


@pytest.mark.parametrize("texts", ["one string", [1], None])
def test_encoders_refuse_what_is_not_a_list_of_texts(texts):
    """form:library "instead of failing deep inside or returning a wrong result": a string is not a list."""
    from amem.language.scripted import WordHashEncoder
    from amem.providers.sentence_encoder import SentenceEncoder

    class Transformer:
        def encode(self, sentences, **options):
            raise AssertionError("the wrong argument reached the transformer")

    for encoder in (WordHashEncoder(), SentenceEncoder("all-MiniLM-L6-v2", transformer=Transformer())):
        refuses(encoder.encode, "texts", texts=texts)


def test_reply_parser_and_lexicon_name_the_wrong_argument():
    """form:library "a clear error that names the argument" for the remaining functions."""
    from amem.language.replies import LinkDecision, parse_reply
    from amem.providers.wordnet_lexicon import WordNetLexicon

    refuses(parse_reply, "reply_text", reply_text=5, reply_type=LinkDecision)
    refuses(parse_reply, "reply_type", reply_text="{}", reply_type=dict)
    lexicon = WordNetLexicon(stemmer=Words(), wordnet=Words())
    refuses(lexicon.stem, "word", word=5)
    refuses(lexicon.list_synonyms, "word", word=None)
