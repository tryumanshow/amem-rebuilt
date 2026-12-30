from typing import Any

import numpy as np
import pytest

from amem.notes.note import Note, embedding_text


def test_parts_in_the_order_of_equation_3() -> None:
    assert embedding_text("said it", ["k1", "k2"], ["g1"], "about it") == "said it k1 k2 g1 about it"
    assert embedding_text("said it", [], [], "") == "said it"


def test_prod_validation_embedding_text() -> None:
    with pytest.raises(TypeError, match="keywords"):
        embedding_text("c", "k1", [], "x")
    with pytest.raises(TypeError, match="tags"):
        embedding_text("c", [], [1], "x")  # type: ignore[list-item]
    with pytest.raises(ValueError, match="content"):
        embedding_text("\ud800", [], [], "x")


@pytest.mark.parametrize(
    ("field_name", "wrong"),
    [
        ("id", " "),
        ("content", None),
        ("keywords", "music"),
        ("embedding", [[1.0]]),
        ("embedding", []),
        ("embedding", [np.nan]),
        ("embedding", [[1.0], [1.0, 2.0]]),
    ],
)
def test_prod_validation_note(field_name: str, wrong: Any) -> None:
    fields: dict[str, Any] = {
        "id": "1",
        "content": "text",
        "time": "",
        "keywords": (),
        "tags": (),
        "context": "",
        "embedding": np.ones(2),
    }
    with pytest.raises((TypeError, ValueError), match=field_name):
        Note(**{**fields, field_name: wrong})


def test_a_later_change_of_a_given_list_does_not_reach_the_note() -> None:
    keywords = ["music"]
    note = Note("1", "I play music", "Monday", keywords, ("art",), "A talk.", np.ones(2))  # type: ignore[arg-type]
    keywords.append("dance")
    assert note.keywords == ("music",)


def test_prod_validation_embedding_too_large_for_the_stored_type() -> None:
    with pytest.raises(ValueError, match="embedding"):
        Note("1", "I play music", "Monday", ("music",), ("art",), "A talk.", np.array([1e300]))
