"""The memory note (Eq. 1) and the text its embedding is made from (Eq. 3)."""

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from amem.notes._checks import check_text, check_texts

__all__ = ["Note", "embedding_text"]


@dataclass(frozen=True)
class Note:
    """One memory: m = {c, t, K, G, X, e, L} (Eq. 1).

    Attributes:
        id: Name of the note inside its memory.
        content: The original interaction, c.
        time: When the interaction took place, as text, t.
        keywords: Keywords written by the language model, K.
        tags: Tags written by the language model, G.
        context: One sentence of context written by the language model, X.
        embedding: Vector of the encoder for the text of the note, e. A copy that cannot be written to, because
            notes share it with the store. Not part of equality.
        links: Ids of the linked notes, L.

    Raises:
        TypeError: If a field has the wrong type.
        ValueError: If `id` is blank or `embedding` is not a vector of finite numbers.
    """

    id: str
    content: str
    time: str
    keywords: tuple[str, ...]
    tags: tuple[str, ...]
    context: str
    embedding: NDArray[np.float32] = field(compare=False, repr=False)
    links: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Check the fields, because a store keeps whatever it is given, and take a copy of the vector."""
        check_text("id", self.id, may_be_blank=False)
        for field_name in ("content", "time", "context"):
            check_text(field_name, getattr(self, field_name))
        for field_name in ("keywords", "tags", "links"):
            object.__setattr__(self, field_name, check_texts(field_name, getattr(self, field_name)))
        try:
            numbers = np.array(self.embedding)
        except ValueError as error:
            raise ValueError("embedding must be a one-dimensional vector") from error
        if numbers.dtype.kind not in "iuf":
            raise TypeError("embedding must hold numbers")
        with np.errstate(over="ignore"):
            is_finite = np.isfinite(numbers.astype(np.float32)).all()  # as a store writes them
        if numbers.ndim != 1 or numbers.size == 0 or not is_finite:
            raise ValueError("embedding must be a one-dimensional vector of finite numbers, not empty")
        numbers.setflags(write=False)
        object.__setattr__(self, "embedding", numbers)


def embedding_text(content: str, keywords: Sequence[str], tags: Sequence[str], context: str) -> str:
    """Join the text parts of a note in the order of Eq. 3; the time is not one of them.

    Args:
        content: The original interaction.
        keywords: Keywords of the note.
        tags: Tags of the note.
        context: Contextual description of the note.

    Returns:
        Content, keywords, tags and context, joined by single spaces; empty parts are left out.
    """
    parts = (
        check_text("content", content),
        *check_texts("keywords", keywords),
        *check_texts("tags", tags),
        check_text("context", context),
    )
    return " ".join(part for part in parts if part)
