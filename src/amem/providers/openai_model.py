"""GPT models through the official structured output API (§4.2)."""

from typing import Any

from amem.language.contracts import ModelReply, ModelRequest
from amem.notes._checks import check_text
from amem.notes.errors import ModelCallError
from amem.providers._chat_completions import (
    CALL_TIMEOUT_SECONDS,
    MAX_RETRIES,
    build_call_arguments,
    read_completion,
)

__all__ = ["OpenAIModel"]


def _make_client() -> Any:
    """Client of the installed library with a time limit and repeated tries."""
    try:
        import openai
    except ImportError as error:
        raise ModelCallError("install the extra: pip install 'amem[openai]'") from error
    try:
        return openai.OpenAI(timeout=CALL_TIMEOUT_SECONDS, max_retries=MAX_RETRIES)
    except openai.OpenAIError as error:
        raise ModelCallError(f"the OpenAI client cannot be made: {error}") from error


class OpenAIModel:
    """A model behind the OpenAI chat completions API; needs the extra `openai`."""

    def __init__(self, model_name: str, client: Any = None) -> None:
        """Choose the model.

        Args:
            model_name: Name of the model, for example `gpt-4o-mini`.
            client: An `openai.OpenAI` client; by default one that reads `OPENAI_API_KEY`, with a time limit
                and repeated tries after passing failures.
        """
        self._model_name = check_text("model_name", model_name, may_be_blank=False)
        self._client = _make_client() if client is None else client
        if not hasattr(self._client, "chat"):
            raise TypeError("client must be an openai.OpenAI client")

    def complete(self, request: ModelRequest) -> ModelReply:
        """Send the prompt and ask for the schema of the request.

        Args:
            request: The request.

        Returns:
            The reply with its token counts.

        Raises:
            ModelCallError: If the service cannot be reached or refuses the request.
            ModelReplyError: If the model declines, or the reply is empty or cut off.
        """
        arguments = build_call_arguments(self._model_name, request)
        try:
            completion = self._client.chat.completions.create(**arguments)
        except Exception as error:
            raise ModelCallError(f"{self._model_name} could not be called: {error}") from error
        return read_completion(completion, self._model_name)
