"""A store in one SQLite file, shared safely by threads and processes."""

import json
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager
from pathlib import Path

import numpy as np

from amem.notes.errors import StoreError
from amem.notes.note import Note
from amem.stores.note_store import StoreSnapshot, check_commit

__all__ = ["SCHEMA_VERSION", "SqliteNoteStore", "migrate"]

# Our choice: the tables have a version, and a file with a higher one is refused, because this code cannot know its
# layout.
SCHEMA_VERSION: int = 1

# Our choice: 30 seconds of waiting for another writer before giving up, far longer than one write takes.
LOCK_TIMEOUT_SECONDS = 30.0

_UPGRADES = (
    (
        "CREATE TABLE note (position INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, content TEXT NOT NULL, "
        "time TEXT NOT NULL, keywords TEXT NOT NULL, tags TEXT NOT NULL, context TEXT NOT NULL, "
        "embedding BLOB NOT NULL, links TEXT NOT NULL)",
        "CREATE TABLE store_state (only_row INTEGER PRIMARY KEY CHECK (only_row = 1), "
        "revision INTEGER NOT NULL, encoder_name TEXT NOT NULL)",
        "INSERT INTO store_state VALUES (1, 0, '')",
    ),
)
# The tables of each version, from 0 on.
_TABLE_NAMES: tuple[frozenset[str], ...] = (frozenset(), frozenset({"note", "store_state"}))
_DOWNGRADES = (("DROP TABLE note", "DROP TABLE store_state"),)
_SELECT = "SELECT id, content, time, keywords, tags, context, embedding, links FROM note ORDER BY position"
_UPSERT = (
    "INSERT INTO note (id, content, time, keywords, tags, context, embedding, links) "
    "VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (id) DO UPDATE SET "
    "content = excluded.content, time = excluded.time, keywords = excluded.keywords, tags = excluded.tags, "
    "context = excluded.context, embedding = excluded.embedding, links = excluded.links"
)


def _check_path(path: str | Path) -> Path:
    """Accept the path of a file and make it absolute."""
    if not isinstance(path, str | Path):
        raise TypeError(f"path must be text or a Path, not {type(path).__name__}")
    if not str(path).strip():
        raise ValueError("path must not be blank")
    return Path(path).absolute()


@contextmanager
def _open_database(path: Path, mode: str) -> Iterator[sqlite3.Connection]:
    """Open the file for one operation; an open transaction is undone at the end, failures become `StoreError`."""
    try:
        connection = sqlite3.connect(
            f"{path.as_uri()}?mode={mode}", uri=True, timeout=LOCK_TIMEOUT_SECONDS, isolation_level=None
        )
        with closing(connection):
            yield connection
    except (sqlite3.Error, UnicodeError) as error:
        raise StoreError(f"cannot use {path} as a store: {error}") from error


def _read_version(connection: sqlite3.Connection) -> int:
    """Version of the tables; refuses a newer one and a database of another program."""
    version = int(connection.execute("PRAGMA user_version").fetchone()[0])
    if version > SCHEMA_VERSION:
        raise StoreError(f"the file has version {version}, this package reads up to {SCHEMA_VERSION}")
    table_names = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    if {name for name in table_names if not name.startswith("sqlite_")} != _TABLE_NAMES[version]:
        raise StoreError("the file is a database of another program")
    return version


def _read_state(connection: sqlite3.Connection) -> StoreSnapshot:
    """Revision, encoder name and the first note."""
    revision, encoder_name = connection.execute("SELECT revision, encoder_name FROM store_state").fetchone()
    first_rows = connection.execute(f"{_SELECT} LIMIT 1").fetchall()
    return StoreSnapshot(revision, encoder_name, tuple(_to_note(row) for row in first_rows))


def _to_row(note: Note) -> tuple[object, ...]:
    """Columns of a note."""
    keywords, tags, links = (json.dumps(texts) for texts in (note.keywords, note.tags, note.links))
    embedding = np.asarray(note.embedding, dtype="<f4").tobytes()
    return (note.id, note.content, note.time, keywords, tags, note.context, embedding, links)


def _to_note(row: tuple[str, str, str, str, str, str, bytes, str]) -> Note:
    """Note of a row."""
    note_id, content, time, keywords, tags, context, embedding, links = row
    try:
        return Note(
            id=note_id,
            content=content,
            time=time,
            keywords=tuple(json.loads(keywords)),
            tags=tuple(json.loads(tags)),
            context=context,
            embedding=np.frombuffer(embedding, dtype="<f4").astype(np.float32),
            links=tuple(json.loads(links)),
        )
    except (TypeError, ValueError) as error:
        raise StoreError(f"the row of note {note_id!r} is damaged: {error}") from error


def migrate(path: str | Path, target_version: int = SCHEMA_VERSION) -> None:
    """Bring the tables of a file to a version, up or down. Version 0 has no tables and no notes.

    Args:
        path: The file; it is made if it does not exist.
        target_version: The wanted version.

    Raises:
        StoreError: If the file cannot be opened or was written by a newer version.
        ValueError: If `target_version` is unknown.
    """
    if isinstance(target_version, bool) or not isinstance(target_version, int):
        raise TypeError(f"target_version must be a whole number, not {type(target_version).__name__}")
    if not 0 <= target_version <= SCHEMA_VERSION:
        raise ValueError(f"target_version must be from 0 to {SCHEMA_VERSION}, not {target_version}")
    with _open_database(_check_path(path), "rwc") as connection:
        connection.execute("BEGIN IMMEDIATE")
        version = _read_version(connection)
        for number in range(version, target_version):
            for statement in _UPGRADES[number]:
                connection.execute(statement)
        for number in range(version, target_version, -1):
            for statement in _DOWNGRADES[number - 1]:
                connection.execute(statement)
        connection.execute(f"PRAGMA user_version = {target_version}")
        connection.execute("COMMIT")


class SqliteNoteStore:
    """Notes in a SQLite file; every commit is one transaction."""

    def __init__(self, path: str | Path) -> None:
        """Open the file, making it if needed.

        Args:
            path: The file.

        Raises:
            StoreError: If the file is not such a store or was written by a newer version.
        """
        self._path = _check_path(path)
        migrate(self._path)

    def load_revision(self) -> int:
        """Read the number of the last commit.

        Returns:
            The revision; 0 for a new store.

        Raises:
            StoreError: If the file cannot be read.
        """
        with _open_database(self._path, "rw") as connection:
            return int(connection.execute("SELECT revision FROM store_state").fetchone()[0])

    def load_snapshot(self) -> StoreSnapshot:
        """Read everything.

        Returns:
            The notes and their revision.

        Raises:
            StoreError: If the file cannot be read.
        """
        with _open_database(self._path, "rw") as connection:
            connection.execute("BEGIN")
            state = _read_state(connection)
            rows = connection.execute(_SELECT).fetchall()
            return StoreSnapshot(state.revision, state.encoder_name, tuple(_to_note(row) for row in rows))

    def commit(
        self, notes: Sequence[Note], encoder_name: str, expected_revision: int, removed_ids: Sequence[str] = ()
    ) -> int:
        """Write new and changed notes and remove others, all or none.

        Args:
            notes: The notes; one with a known id replaces that note, any other goes to the end.
            encoder_name: Encoder of the embeddings.
            expected_revision: The revision the change is based on.
            removed_ids: Ids of the notes to remove; unknown ones are passed over.

        Returns:
            The new revision.

        Raises:
            StoreConflictError: If the store has another revision.
            StoreError: If the store holds vectors of another encoder or cannot be written.
        """
        with _open_database(self._path, "rw") as connection:
            connection.execute("BEGIN IMMEDIATE")
            check_commit(notes, encoder_name, expected_revision, _read_state(connection), removed_ids)
            connection.executemany("DELETE FROM note WHERE id = ?", [(note_id,) for note_id in removed_ids])
            connection.executemany(_UPSERT, [_to_row(note) for note in notes])
            connection.execute(
                "UPDATE store_state SET revision = ?, encoder_name = ?", (expected_revision + 1, encoder_name)
            )
            connection.execute("COMMIT")
            return expected_revision + 1
