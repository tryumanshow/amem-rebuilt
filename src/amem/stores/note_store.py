"""The contract of a store of notes, and the store that lives in the process."""

import threading
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from amem.notes._checks import check_text, check_texts
from amem.notes.errors import StoreConflictError, StoreError
from amem.notes.note import Note

__all__ = ["STORE_METHODS", "InMemoryNoteStore", "NoteStore", "StoreSnapshot"]

# What a store must have, for the check of an argument.
STORE_METHODS: tuple[str, ...] = ("load_revision", "load_snapshot", "commit")


@dataclass(frozen=True)
class StoreSnapshot:
    """Everything a store holds at one moment.

    Attributes:
        revision: Counts the commits; 0 for a new store.
        encoder_name: Encoder of the embeddings; empty for a new store.
        notes: The notes, oldest first.
    """

    revision: int
    encoder_name: str
    notes: tuple[Note, ...]


def check_commit(
    notes: Sequence[Note],
    encoder_name: str,
    expected_revision: int,
    present: StoreSnapshot,
    removed_ids: Sequence[str] = (),
) -> None:
    """Refuse a commit that does not fit the store; every store applies the same rules.

    Args:
        notes: The notes to write.
        encoder_name: Encoder of their embeddings.
        expected_revision: The revision the change is based on.
        present: What the store holds; of its notes, one is enough.
        removed_ids: Ids of the notes to remove.

    Raises:
        TypeError: If an argument has the wrong type.
        ValueError: If `encoder_name` is blank, `expected_revision` is negative, or a note is written and removed.
        StoreConflictError: If the revisions differ.
        StoreError: If the encoders or the lengths of the embeddings differ.
    """
    if not isinstance(notes, Sequence) or not all(isinstance(note, Note) for note in notes):
        raise TypeError("notes must be a sequence of Note")
    check_text("encoder_name", encoder_name, may_be_blank=False)
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int):
        raise TypeError(f"expected_revision must be a whole number, not {type(expected_revision).__name__}")
    if expected_revision < 0:
        raise ValueError(f"expected_revision must not be negative, but is {expected_revision}")
    if both := {note.id for note in notes} & set(check_texts("removed_ids", removed_ids)):
        raise ValueError(f"removed_ids must not name notes that are written too: {sorted(both)}")
    if expected_revision != present.revision:
        raise StoreConflictError(f"the store is at revision {present.revision}, the change is for {expected_revision}")
    if present.encoder_name and encoder_name != present.encoder_name:
        raise StoreError(f"the store holds vectors of {present.encoder_name!r}, not of {encoder_name!r}")
    dimensions = {len(note.embedding) for note in (*notes, *present.notes[:1])}
    if len(dimensions) > 1:
        raise StoreError(f"one store cannot hold vectors of the lengths {sorted(dimensions)}")


class NoteStore(Protocol):
    """Keeps the notes of one memory."""

    def load_revision(self) -> int:
        """Read the number of the last commit.

        Returns:
            The revision; 0 for a new store.
        """
        ...

    def load_snapshot(self) -> StoreSnapshot:
        """Read everything.

        Returns:
            The notes and their revision.
        """
        ...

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
        """
        ...


class InMemoryNoteStore:
    """A store that ends with the process."""

    def __init__(self) -> None:
        """Make an empty store."""
        self._lock = threading.Lock()
        self._snapshot = StoreSnapshot(0, "", ())

    def load_revision(self) -> int:
        """Read the number of the last commit.

        Returns:
            The revision; 0 for a new store.
        """
        return self._snapshot.revision

    def load_snapshot(self) -> StoreSnapshot:
        """Read everything.

        Returns:
            The notes and their revision.
        """
        return self._snapshot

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
            StoreError: If the store holds vectors of another encoder.
        """
        with self._lock:
            check_commit(notes, encoder_name, expected_revision, self._snapshot, removed_ids)
            notes_by_id = {note.id: note for note in self._snapshot.notes if note.id not in removed_ids}
            notes_by_id.update((note.id, note) for note in notes)
            self._snapshot = StoreSnapshot(expected_revision + 1, encoder_name, tuple(notes_by_id.values()))
            return self._snapshot.revision
