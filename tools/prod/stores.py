"""Three checks of the stores: `migrations`, `parity` and `writers`."""

import json
import multiprocessing
import sqlite3
import sys
import tempfile
from pathlib import Path

import numpy as np

from amem import AgenticMemory, InMemoryNoteStore, NoteStore, SqliteNoteStore, StoreConflictError
from amem.language.contracts import ModelRequest
from amem.language.scripted import ScriptedModel, WordHashEncoder
from amem.stores.sqlite_store import SCHEMA_VERSION, migrate

WRITERS, NOTES_PER_WRITER = 4, 15
CONTENTS = ("Nora took up photography", "Emil plays music", "Nora won a photography prize", "Music and photography")


def write_reply(request: ModelRequest) -> str:
    """Link with every earlier note, update the most similar one, and answer."""
    replies: dict[str, object] = {
        "analysis": {"keywords": ["art"], "context": "A talk.", "tags": ["hobby"]},
        "link": {"suggested_connections": list(request.note_ids)},
        "evolution": {
            "should_evolve": True,
            "actions": ["update_neighbor"],
            "suggested_connections": [],
            "tags_to_update": [],
            "new_context_neighborhood": [f"Seen again after note {len(request.note_ids)}."],
            "new_tags_neighborhood": [],
        },
        "answer": {"answer": "photography"},
    }
    return json.dumps(replies[request.step])


def open_memory(store: NoteStore) -> AgenticMemory:
    """A memory with scripted replies."""
    return AgenticMemory(ScriptedModel(write_reply), WordHashEncoder(), store)


def check_migrations(folder: Path) -> dict[str, int]:
    """Up, down and up again on an empty file; every step must leave the tables of its version."""
    path, failed_steps = folder / "memory.db", 0
    for version in (SCHEMA_VERSION, 0, SCHEMA_VERSION):
        migrate(path, version)
        connection = sqlite3.connect(path)
        tables = connection.execute("SELECT count(*) FROM sqlite_master WHERE type = 'table'").fetchone()[0]
        stored_version = connection.execute("PRAGMA user_version").fetchone()[0]
        connection.close()
        failed_steps += stored_version != version or (tables > 0) != (version > 0)
    open_memory(SqliteNoteStore(path)).add(CONTENTS[0], "Monday")
    failed_steps += len(SqliteNoteStore(path).load_snapshot().notes) != 1
    return {"failed_steps": failed_steps}


def play(store: NoteStore) -> list[object]:
    """What a caller sees while a memory grows, with the refused writes."""
    memory, seen = open_memory(store), []
    for content in CONTENTS:
        memory.add(content, "Monday")
        seen.append(memory.notes)
        seen.append([(hit.note.id, hit.similarity, hit.is_linked) for hit in memory.retrieve("photography", k=2)])
    snapshot = store.load_snapshot()
    seen.append([note.embedding.tolist() for note in snapshot.notes])
    seen.append((snapshot.revision, snapshot.encoder_name))
    for encoder_name, revision in (("word-hash", 0), ("another", snapshot.revision)):
        try:
            store.commit(snapshot.notes[:1], encoder_name, revision)
        except Exception as error:
            seen.append((type(error).__name__, str(error)))
    return seen


def check_parity(folder: Path) -> dict[str, int]:
    """The same conversation on both stores."""
    pairs = list(zip(play(InMemoryNoteStore()), play(SqliteNoteStore(folder / "memory.db")), strict=True))
    return {"scenarios": len(pairs), "mismatches": sum(left != right for left, right in pairs)}


def write_notes(path: Path, writer: int) -> None:
    """One process that adds notes and tries again after a conflict."""
    memory = open_memory(SqliteNoteStore(path))
    for number in range(NOTES_PER_WRITER):
        while True:
            try:
                memory.add(f"note {number} of writer {writer}", "Monday")
                break
            except StoreConflictError:
                continue


def check_writers(folder: Path) -> dict[str, int]:
    """Several processes add to one file; nothing is lost, doubled or half linked."""
    path = folder / "memory.db"
    SqliteNoteStore(path)
    context = multiprocessing.get_context("spawn")
    processes = [context.Process(target=write_notes, args=(path, writer)) for writer in range(WRITERS)]
    for process in processes:
        process.start()
    for process in processes:
        process.join()
    notes = {note.id: note for note in SqliteNoteStore(path).load_snapshot().notes}
    expected = {f"note {number} of writer {writer}" for number in range(NOTES_PER_WRITER) for writer in range(WRITERS)}
    contents = [note.content for note in notes.values()]
    one_sided = sum(note.id not in notes[link].links for note in notes.values() for link in note.links)
    broken = sum(not np.isfinite(note.embedding).all() for note in notes.values())
    faults = len(expected ^ set(contents)) + len(contents) - len(set(contents)) + one_sided + broken
    faults += sum(process.exitcode != 0 for process in processes)
    return {"replicas": len({process.pid for process in processes}), "inconsistencies": faults, "notes": len(notes)}


def main() -> None:
    """Run one check and print its evidence."""
    checks = {"migrations": check_migrations, "parity": check_parity, "writers": check_writers}
    with tempfile.TemporaryDirectory() as folder:
        evidence = checks[sys.argv[1]](Path(folder))
    print("EVIDENCE " + json.dumps(evidence))
    sys.exit(1 if any(evidence.get(key) for key in ("failed_steps", "mismatches", "inconsistencies")) else 0)


if __name__ == "__main__":
    main()
