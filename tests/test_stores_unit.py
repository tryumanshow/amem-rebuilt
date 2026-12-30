import sqlite3
import threading
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from amem.notes.errors import StoreConflictError, StoreError
from amem.notes.note import Note
from amem.stores import sqlite_store
from amem.stores.note_store import InMemoryNoteStore, NoteStore
from amem.stores.sqlite_store import SqliteNoteStore, migrate


def make_note(note_id: str, content: str = "c") -> Note:
    vector = np.asarray([0.25, -1.5], dtype=np.float32)
    return Note(note_id, content, "noon", ("k", "ü"), (), "x", vector, ("9",))


@pytest.fixture(params=["memory", "sqlite"])
def store(request: pytest.FixtureRequest, tmp_path: Path) -> NoteStore:
    return InMemoryNoteStore() if request.param == "memory" else SqliteNoteStore(tmp_path / "a b?#.db")


def test_commit_replaces_in_place(store: NoteStore) -> None:
    assert store.load_snapshot().notes == ()
    assert store.commit([make_note("1"), make_note("2")], "e", 0) == 1
    assert store.commit([make_note("1", "new"), make_note("3")], "e", 1) == 2
    snapshot = store.load_snapshot()
    assert (snapshot.revision, snapshot.encoder_name, store.load_revision()) == (2, "e", 2)
    assert snapshot.notes == (make_note("1", "new"), make_note("2"), make_note("3"))
    np.testing.assert_array_equal(snapshot.notes[0].embedding, make_note("1").embedding)


def test_conflict_and_other_encoder_change_nothing(store: NoteStore) -> None:
    store.commit([make_note("1")], "e", 0)
    with pytest.raises(StoreConflictError):
        store.commit([make_note("2")], "e", 0)
    with pytest.raises(StoreError, match="other"):
        store.commit([make_note("2")], "other", 1)
    assert store.load_snapshot().notes == (make_note("1"),)


def test_commit_removes_and_writes_together(store: NoteStore) -> None:
    store.commit([make_note("1"), make_note("2"), make_note("3")], "e", 0)
    assert store.commit([make_note("1", "new")], "e", 1, removed_ids=["2", "unknown"]) == 2
    assert store.load_snapshot().notes == (make_note("1", "new"), make_note("3"))
    with pytest.raises(StoreConflictError):
        store.commit([], "e", 1, removed_ids=["1"])
    with pytest.raises(ValueError, match="removed_ids"):
        store.commit([make_note("1")], "e", 2, removed_ids=["1"])
    with pytest.raises(TypeError, match="removed_ids"):
        store.commit([], "e", 2, removed_ids="1")
    assert store.load_snapshot().notes == (make_note("1", "new"), make_note("3"))
    assert store.commit([], "e", 2, removed_ids=["1", "3"]) == 3
    assert store.load_snapshot().notes == ()


def test_overlapping_commits_let_one_win(store: NoteStore) -> None:
    barrier = threading.Barrier(8)
    outcomes: list[str] = []

    def write(number: int) -> None:
        barrier.wait()
        try:
            store.commit([make_note(str(number))], "e", 0)
            outcomes.append("written")
        except StoreConflictError:
            outcomes.append("conflict")

    threads = [threading.Thread(target=write, args=(number,)) for number in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(outcomes) == ["conflict"] * 7 + ["written"]
    assert len(store.load_snapshot().notes) == 1


def test_foreign_files_are_refused_and_kept(tmp_path: Path) -> None:
    text_file = tmp_path / "text.db"
    text_file.write_text("a text file that is not a database, long enough to have a header" * 3)
    with pytest.raises(StoreError):
        SqliteNoteStore(text_file)
    assert text_file.read_text().startswith("a text file")
    other = tmp_path / "other.db"
    with sqlite3.connect(other) as connection:
        connection.execute("CREATE TABLE theirs (x)")
    with pytest.raises(StoreError, match="another program"):
        SqliteNoteStore(other)
    newer = tmp_path / "newer.db"
    with sqlite3.connect(newer) as connection:
        connection.execute("PRAGMA user_version = 99")
    with pytest.raises(StoreError, match="99"):
        SqliteNoteStore(newer)


def test_missing_file_is_not_replaced_by_an_empty_one(tmp_path: Path) -> None:
    store = SqliteNoteStore(tmp_path / "a.db")
    (tmp_path / "a.db").rename(tmp_path / "moved.db")
    with pytest.raises(StoreError):
        store.load_revision()
    assert not (tmp_path / "a.db").exists()


def test_migrate_down_and_up(tmp_path: Path) -> None:
    store = SqliteNoteStore(tmp_path / "a.db")
    store.commit([make_note("1")], "e", 0)
    migrate(tmp_path / "a.db", 0)
    migrate(tmp_path / "a.db")
    assert store.load_snapshot().notes == ()


def test_prod_validation_stores(store: NoteStore, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="expected_revision"):
        store.commit([], "e", -1)
    with pytest.raises(TypeError, match="notes"):
        store.commit(["note"], "e", 0)  # type: ignore[list-item]
    with pytest.raises(ValueError, match="encoder_name"):
        store.commit([], " ", 0)
    with pytest.raises(ValueError, match="target_version"):
        migrate(tmp_path / "b.db", 2)
    with pytest.raises(ValueError, match="path"):
        SqliteNoteStore("")


def test_one_length_of_vectors_per_store(store: NoteStore) -> None:
    store.commit([make_note("1")], "e", 0)
    longer = replace(make_note("2"), embedding=np.ones(3, dtype=np.float32))
    with pytest.raises(StoreError, match="lengths"):
        store.commit([longer], "e", 1)
    assert store.load_revision() == 1


def test_tables_of_sqlite_itself_and_of_later_versions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "a.db"
    SqliteNoteStore(path).commit([make_note("1")], "e", 0)
    with sqlite3.connect(path) as connection:
        connection.execute("ANALYZE")
    assert SqliteNoteStore(path).load_revision() == 1
    monkeypatch.setattr(sqlite_store, "SCHEMA_VERSION", 2)
    monkeypatch.setattr(sqlite_store, "_UPGRADES", (*sqlite_store._UPGRADES, ("CREATE TABLE extra (x)",)))
    monkeypatch.setattr(sqlite_store, "_TABLE_NAMES", (*sqlite_store._TABLE_NAMES, {"note", "store_state", "extra"}))
    monkeypatch.setattr(migrate, "__defaults__", (2,))
    migrate(path)
    assert len(SqliteNoteStore(path).load_snapshot().notes) == 1


def test_damaged_row_is_a_store_error(tmp_path: Path) -> None:
    path = tmp_path / "a.db"
    store = SqliteNoteStore(path)
    store.commit([make_note("1")], "e", 0)
    with sqlite3.connect(path) as connection:
        connection.execute("UPDATE note SET links = '[1'")
    with pytest.raises(StoreError, match="note '1'"):
        store.load_snapshot()
