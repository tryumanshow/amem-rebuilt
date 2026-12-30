"""The notes of a memory in the process, with the index that searches them."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from amem.notes.note import Note
from amem.notes.similarity import VectorIndex

__all__ = ["NoteCollection"]


class NoteCollection:
    """Notes in the order they were added, one vector per note."""

    def __init__(self, notes: Sequence[Note], revision: int) -> None:
        """Index notes.

        Args:
            notes: The notes, oldest first.
            revision: Revision of the store they come from.
        """
        self.revision = revision
        self._notes: list[Note] = []
        self._positions: dict[str, int] = {}
        self._index = VectorIndex()
        for note in notes:
            self._put(note)

    @property
    def notes(self) -> tuple[Note, ...]:
        """All notes, oldest first."""
        return tuple(self._notes)

    @property
    def note_ids(self) -> tuple[str, ...]:
        """Ids of all notes, oldest first."""
        return tuple(self._positions)

    def apply(self, notes: Sequence[Note], revision: int) -> None:
        """Take over new and changed notes.

        Args:
            notes: The notes; one with a known id replaces that note.
            revision: Revision of the store after the change.
        """
        for note in notes:
            self._put(note)
        self.revision = revision

    def find_nearest(self, vector: NDArray[np.float32], k: int) -> list[tuple[Note, float]]:
        """The k notes most similar to a vector (Eq. 5 and 10).

        Args:
            vector: The vector of a note or a query.
            k: How many to return at most.

        Returns:
            Notes with their similarity, best first.
        """
        return [(self._notes[hit.position], hit.similarity) for hit in self._index.search(vector, k)]

    def list_linked(self, notes: Sequence[Note]) -> list[Note]:
        """Notes linked to some notes and not among them.

        Args:
            notes: The notes whose links are followed, one step; a link to an unknown note is passed over.

        Returns:
            The linked notes, each once, in the order of the notes that bring them.
        """
        own_ids = {note.id for note in notes}
        linked_ids = dict.fromkeys(link for note in notes for link in note.links if link not in own_ids)
        return [self._notes[self._positions[note_id]] for note_id in linked_ids if note_id in self._positions]

    def find(self, note_id: str) -> Note | None:
        """The note with an id, or None.

        Args:
            note_id: The id.

        Returns:
            The note as it stands.
        """
        position = self._positions.get(note_id)
        return None if position is None else self._notes[position]

    def _put(self, note: Note) -> None:
        """Replace the note with this id, or add it at the end."""
        position = self._positions.get(note.id)
        if position is None:
            self._index.append(note.embedding)
            self._positions[note.id] = len(self._notes)
            self._notes.append(note)
        else:
            self._index.replace(position, note.embedding)
            self._notes[position] = note
