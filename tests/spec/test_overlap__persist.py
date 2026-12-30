"""The text encoder of the experiments, and a memory that outlives its object and its process."""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from helpers_overlap import (
    CONCERT,
    ENTRIES,
    EVOLVED_CONTEXT,
    GARDEN,
    describe_memory,
    describe_notes,
    fill_memory,
    open_memory,
    reply_text,
)


class RecordingTransformer:
    """Stands in for the loaded sentence-transformers model."""

    def __init__(self):
        self.texts = []

    def encode(self, sentences, **_options):
        self.texts.extend(sentences)
        return np.ones((len(sentences), 3), dtype=np.float32)


def run_python(code, path, hash_seed):
    """Run code in a new interpreter; text hashes differ between seeds."""
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, sys.path)), "PYTHONHASHSEED": hash_seed}
    command = [sys.executable, "-c", code, str(path)]
    out = subprocess.run(command, env=env, capture_output=True, text=True, timeout=120, check=False)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_embedding_model_name():
    """§4.2 Implementation Details "all-minilm-l6-v2 model across all experiments"."""
    from amem.settings.config import EMBEDDING_MODEL

    assert EMBEDDING_MODEL.lower().split("/")[-1] == "all-minilm-l6-v2"


def test_default_encoder_serves_notes_and_queries():
    """§4.2 Implementation Details "For text embedding, we implement the all-minilm-l6-v2 model"."""
    from amem.language.scripted import ScriptedModel
    from amem.memory.agentic_memory import AgenticMemory
    from amem.providers.sentence_encoder import SentenceEncoder
    from amem.stores.note_store import InMemoryNoteStore

    transformer = RecordingTransformer()
    encoder = SentenceEncoder(transformer=transformer)
    store = InMemoryNoteStore()
    memory = AgenticMemory(ScriptedModel(reply_text), encoder, store)
    memory.add(*ENTRIES[0])
    memory.retrieve("who grows tomatoes?", k=1)

    assert encoder.name.lower().split("/")[-1] == "all-minilm-l6-v2"
    assert store.load_snapshot().encoder_name == encoder.name
    assert any(GARDEN in text for text in transformer.texts)
    assert "who grows tomatoes?" in transformer.texts


@pytest.mark.parametrize("path_type", [str, Path])
def test_reloaded_memory_gives_identical_results(tmp_path, path_type):
    """form:library "the loaded object gives identical results on the same inputs"."""
    path = path_type(tmp_path / "memory.db")
    built = fill_memory(path)
    expected = describe_memory(built)
    # The file must hold more than what add() was given: links and evolved fields.
    assert [note["content"] for note in expected["notes"]] == [content for content, _ in ENTRIES]
    assert any(note["links"] for note in expected["notes"])
    assert any(note["context"] == EVOLVED_CONTEXT for note in expected["notes"])

    assert describe_memory(open_memory(path)) == expected


def test_empty_memory_reloads_empty(tmp_path):
    """form:library "can be saved to a file and loaded back"."""
    path = tmp_path / "memory.db"
    open_memory(path)
    loaded = open_memory(path)

    assert loaded.notes == ()
    assert loaded.retrieve("garden", k=3) == ()


def test_reloaded_memory_keeps_growing(tmp_path):
    """form:library "saved to a file and loaded back": a note added after loading is saved as well."""
    path = tmp_path / "memory.db"
    first = open_memory(path)
    first.add(*ENTRIES[0])
    first.add(*ENTRIES[1])
    old_ids = [note.id for note in first.notes]

    second = open_memory(path)
    added = second.add(*ENTRIES[2])
    third = open_memory(path)

    assert [note.id for note in third.notes] == [*old_ids, added.id]
    assert third.notes[-1].content == CONCERT
    assert describe_notes(third) == describe_notes(second)


LOAD_CODE = """
import json, sys
from helpers_overlap import describe_memory, open_memory
print(json.dumps(describe_memory(open_memory(sys.argv[1]))))
"""
SAVE_CODE = """
import json, sys
from helpers_overlap import describe_memory, fill_memory
print(json.dumps(describe_memory(fill_memory(sys.argv[1]))))
"""


@pytest.mark.parametrize("hash_seed", ["1", "2"])
def test_memory_saved_here_works_in_fresh_process(tmp_path, hash_seed):
    """form:library "loaded and used in a separate, freshly started Python process"."""
    path = tmp_path / "memory.db"
    expected = describe_memory(fill_memory(path))

    assert run_python(LOAD_CODE, path, hash_seed) == expected


def test_memory_saved_by_ended_process_works_here(tmp_path):
    """form:library "An object saved by one process can be loaded"."""
    path = tmp_path / "memory.db"
    expected = run_python(SAVE_CODE, path, "3")

    assert len(expected["notes"]) == len(ENTRIES)
    assert describe_memory(open_memory(path)) == expected
