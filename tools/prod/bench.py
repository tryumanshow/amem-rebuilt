"""Time `retrieve` and `add` on a SQLite store of 10,000 notes with a model that answers at once."""

import json
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from time import perf_counter

import numpy as np

from amem import AgenticMemory, Note, SqliteNoteStore
from amem.language.scripted import ScriptedModel

NOTE_COUNT, DIMENSION, REPEATS = 10_000, 384, 50
TARGETS_MS = {"retrieve": 100, "add": 500}
REPLIES = {
    "analysis": {"keywords": ["music"], "context": "A talk.", "tags": ["art"]},
    "link": {"suggested_connections": []},
    "evolution": {
        "should_evolve": True,
        "actions": ["update_neighbor"],
        "suggested_connections": [],
        "tags_to_update": [],
        "new_context_neighborhood": [f"Context {number}." for number in range(10)],
        "new_tags_neighborhood": [],
    },
}


class RandomEncoder:
    """Vectors of the size of the encoder of the paper, without its cost."""

    name = "random"

    def __init__(self) -> None:
        self._numbers = np.random.default_rng(0)

    def encode(self, texts: Sequence[str]) -> list[np.ndarray]:
        return list(self._numbers.standard_normal((len(texts), DIMENSION), dtype=np.float32))


def measure_p95(action: Callable[[int], object]) -> float:
    """The 95th percentile of the time of an action, in milliseconds."""
    seconds = []
    for number in range(REPEATS):
        started = perf_counter()
        action(number)
        seconds.append(perf_counter() - started)
    return round(float(np.percentile(seconds, 95)) * 1000, 2)


def main() -> None:
    """Fill the store, measure, and print the evidence."""
    encoder = RandomEncoder()
    vectors = encoder.encode([""] * NOTE_COUNT)
    notes = [
        Note(str(number), f"note {number}", "Monday", ("music",), ("art",), "A talk.", vector)
        for number, vector in enumerate(vectors, 1)
    ]
    with tempfile.TemporaryDirectory() as folder:
        store = SqliteNoteStore(Path(folder) / "memory.db")
        store.commit(notes, encoder.name, 0)
        memory = AgenticMemory(ScriptedModel(lambda request: json.dumps(REPLIES[request.step])), encoder, store)
        p95_ms = {
            "retrieve": measure_p95(lambda number: memory.retrieve(f"query {number}")),
            "add": measure_p95(lambda number: memory.add(f"new note {number}", "Monday")),
        }
    missed = [name for name, target in TARGETS_MS.items() if p95_ms[name] > target]
    evidence = {
        "notes": NOTE_COUNT,
        "dimension": DIMENSION,
        "p95_ms": p95_ms["retrieve"],
        "add_p95_ms": p95_ms["add"],
        "target_missed": len(missed),
    }
    print("EVIDENCE " + json.dumps(evidence))


if __name__ == "__main__":
    main()
