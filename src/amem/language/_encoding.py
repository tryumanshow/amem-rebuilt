"""Calling a text encoder and checking what it returns."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from amem.language.contracts import TextEncoder
from amem.notes.errors import AmemError, EncoderError

__all__ = ["encode_texts"]


def encode_texts(encoder: TextEncoder, texts: Sequence[str]) -> list[NDArray[np.float32]]:
    """Encode texts and refuse vectors that cannot be compared.

    Args:
        encoder: The text encoder.
        texts: The texts.

    Returns:
        One vector per text, all of one dimension.

    Raises:
        EncoderError: If the encoder fails or returns unusable vectors.
    """
    encoder_name = getattr(encoder, "name", "the encoder")
    try:
        vectors = [np.asarray(vector, dtype=np.float32) for vector in encoder.encode(texts)]
    except AmemError:
        raise
    except Exception as error:
        raise EncoderError(f"{encoder_name} could not encode: {error}") from error
    if len(vectors) != len(texts):
        raise EncoderError(f"{encoder_name} returned {len(vectors)} vectors for {len(texts)} texts")
    if any(vector.ndim != 1 or vector.size == 0 or not np.isfinite(vector).all() for vector in vectors):
        raise EncoderError(f"{encoder_name} must return one-dimensional vectors of finite numbers")
    if len({vector.size for vector in vectors}) > 1:
        raise EncoderError(f"{encoder_name} returned vectors of different lengths")
    return vectors
