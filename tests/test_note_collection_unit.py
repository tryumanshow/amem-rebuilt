"""The notes in memory: links and searches."""

import numpy as np

from amem.memory._note_collection import NoteCollection
from amem.notes.note import Note


def make_note(note_id: str, links: tuple[str, ...]) -> Note:
    return Note(
        id=note_id,
        content="text",
        time="",
        keywords=("a",),
        tags=("b",),
        context="c",
        embedding=np.ones(2, dtype=np.float32),
        links=links,
    )


def test_a_link_to_a_note_that_is_not_there_is_passed_over() -> None:
    first = make_note("1", ("2", "99"))
    collection = NoteCollection((first, make_note("2", ("1",))), 1)

    assert [note.id for note in collection.list_linked([first])] == ["2"]
