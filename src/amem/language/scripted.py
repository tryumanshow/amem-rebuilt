"""Stand-ins for a model and an encoder: no network, the same output for the same input."""

import re
import zlib
from collections.abc import Callable, Sequence

import numpy as np
from numpy.typing import NDArray

from amem.language.contracts import ModelReply, ModelRequest
from amem.notes._checks import check_texts

__all__ = ["ScriptedModel", "WordHashEncoder"]


# Our choice: 512 buckets, so that the words of a short conversation rarely share one.
BUCKET_COUNT = 512


class ScriptedModel:
    """A language model whose replies come from a function.

    Attributes:
        requests: Every request received, oldest first.
    """

    def __init__(self, reply_text: Callable[[ModelRequest], str]) -> None:
        """Keep the function.

        Args:
            reply_text: Gives the text of the reply to a request.
        """
        if not callable(reply_text):
            raise TypeError("reply_text must be a function")
        self.requests: list[ModelRequest] = []
        self._reply_text = reply_text

    def complete(self, request: ModelRequest) -> ModelReply:
        """Record the request and answer it.

        Args:
            request: The request.

        Returns:
            The text of the function, with words counted as tokens.
        """
        if not isinstance(request, ModelRequest):
            raise TypeError(f"request must be a ModelRequest, not {type(request).__name__}")
        self.requests.append(request)
        text = self._reply_text(request)
        return ModelReply(text, "scripted", len(request.prompt.split()), len(text.split()))


class WordHashEncoder:
    """Counts words into a fixed number of buckets: texts that share words are similar."""

    name = "word-hash"

    def encode(self, texts: Sequence[str]) -> list[NDArray[np.float32]]:
        """Encode texts.

        Args:
            texts: The texts.

        Returns:
            One vector of word counts per text.
        """
        vectors = []
        for text in check_texts("texts", texts):
            vector = np.zeros(BUCKET_COUNT, dtype=np.float32)
            for word in re.findall(r"\w+", text.lower()):
                vector[zlib.crc32(word.encode()) % BUCKET_COUNT] += 1
            vectors.append(vector)
        return vectors
