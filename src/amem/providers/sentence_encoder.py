"""The sentence encoder of the paper, all-MiniLM-L6-v2 by default (§4.2)."""

from collections.abc import Sequence
from typing import Any

import numpy as np
from numpy.typing import NDArray

from amem.notes._checks import check_text, check_texts
from amem.notes.errors import EncoderError
from amem.settings.config import EMBEDDING_MODEL

__all__ = ["SentenceEncoder"]


def _load_transformer(name: str) -> Any:
    """Load an encoder with the installed library; the first use downloads it."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise EncoderError("install the extra: pip install 'amem[encoder]'") from error
    try:
        return SentenceTransformer(name)
    except Exception as error:
        raise EncoderError(f"{name} could not be loaded: {error}") from error


class SentenceEncoder:
    """An encoder of the sentence-transformers library; needs the extra `encoder`.

    Attributes:
        name: Name of the encoder.
    """

    def __init__(self, name: str = EMBEDDING_MODEL, transformer: Any = None) -> None:
        """Load the encoder.

        Args:
            name: Name of the encoder.
            transformer: A loaded `SentenceTransformer`; by default the one called `name` is loaded.
        """
        self.name = check_text("name", name, may_be_blank=False)
        self._transformer = _load_transformer(name) if transformer is None else transformer
        if not callable(getattr(self._transformer, "encode", None)):
            raise TypeError("transformer must have the method encode")

    def encode(self, texts: Sequence[str]) -> list[NDArray[np.float32]]:
        """Encode texts.

        Args:
            texts: The texts.

        Returns:
            One vector per text.
        """
        checked_texts = list(check_texts("texts", texts))
        try:
            vectors = self._transformer.encode(checked_texts, convert_to_numpy=True, show_progress_bar=False)
        except Exception as error:
            raise EncoderError(f"{self.name} could not encode: {error}") from error
        return [np.asarray(vector, dtype=np.float32) for vector in vectors]
