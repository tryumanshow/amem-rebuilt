"""What the memory needs from a language model and from a text encoder."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, get_args

from numpy.typing import ArrayLike

from amem.notes._checks import check_count, check_text, check_texts

__all__ = ["LanguageModel", "ModelReply", "ModelRequest", "Step", "TextEncoder"]

# `query` is asked only by the authors' way (amem.memory.official).
Step = Literal["analysis", "link", "evolution", "answer", "query"]


@dataclass(frozen=True)
class ModelRequest:
    """One call of the language model.

    Attributes:
        step: Which step of the method asks.
        prompt: The whole prompt.
        note_ids: Ids of the notes stored so far, oldest first.
        response_schema: JSON schema of the reply.

    Raises:
        TypeError: If a field has the wrong type.
        ValueError: If `step` is unknown.
    """

    step: Step
    prompt: str
    note_ids: tuple[str, ...]
    response_schema: Mapping[str, object]

    def __post_init__(self) -> None:
        """Check the fields, because callers of a model may make requests of their own."""
        if self.step not in get_args(Step):
            raise ValueError(f"step must be one of {', '.join(get_args(Step))}, not {self.step!r}")
        check_text("prompt", self.prompt)
        object.__setattr__(self, "note_ids", check_texts("note_ids", self.note_ids))
        if not isinstance(self.response_schema, Mapping):
            raise TypeError(f"response_schema must be a mapping, not {type(self.response_schema).__name__}")
        try:
            json.dumps(dict(self.response_schema))
        except (TypeError, ValueError) as error:
            raise TypeError(f"response_schema must be a JSON object: {error}") from error


@dataclass(frozen=True)
class ModelReply:
    """The reply of a language model.

    Attributes:
        text: The reply, JSON text in the asked schema.
        model_name: The model that answered.
        input_tokens: Tokens read.
        output_tokens: Tokens written.

    Raises:
        TypeError: If a field has the wrong type.
        ValueError: If a number of tokens is negative.
    """

    text: str
    model_name: str = ""
    input_tokens: int = 0
    output_tokens: int = 0

    def __post_init__(self) -> None:
        """Check the fields, because models of other packages fill them."""
        check_text("text", self.text)
        check_text("model_name", self.model_name)
        check_count("input_tokens", self.input_tokens, minimum=0)
        check_count("output_tokens", self.output_tokens, minimum=0)


class LanguageModel(Protocol):
    """A language model that answers one prompt with JSON text."""

    def complete(self, request: ModelRequest) -> ModelReply:
        """Answer one request.

        Args:
            request: The prompt and the form of the reply.

        Returns:
            The reply.
        """
        ...


class TextEncoder(Protocol):
    """A text encoder; notes and queries go through the same one."""

    @property
    def name(self) -> str:
        """Name of the encoder; a store refuses vectors of another one."""
        ...

    def encode(self, texts: Sequence[str]) -> Sequence[ArrayLike]:
        """Encode texts.

        Args:
            texts: The texts.

        Returns:
            One vector per text, in the same order, all of one dimension.
        """
        ...
