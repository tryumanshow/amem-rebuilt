"""Other models, local ones on Ollama among them, with structured output managed by LiteLLM (§4.2)."""

import time
from collections.abc import Callable
from typing import Any

from amem.language.contracts import ModelReply, ModelRequest
from amem.notes._checks import check_count, check_seconds, check_text
from amem.notes.errors import ModelCallError
from amem.providers._chat_completions import (
    CALL_TIMEOUT_SECONDS,
    MAX_RETRIES,
    build_call_arguments,
    read_completion,
)

__all__ = ["LiteLLMModel"]

# HTTP: time-out, conflict and too many requests pass by themselves.
PASSING_STATUS_CODES = (408, 409, 429)
# HTTP: from here on the service itself has failed, which often passes too.
FIRST_SERVER_ERROR = 500
# Our choice: half a second before the second try. The wait doubles after each further try, to spare a busy service.
FIRST_WAIT_SECONDS = 0.5


def _load_completion() -> Any:
    """The completion function of the installed library."""
    try:
        from litellm import completion
    except ImportError as error:
        raise ModelCallError("install the extra: pip install 'amem[litellm]'") from error
    return completion


def _may_pass(error: Exception) -> bool:
    """Whether a later try can work: LiteLLM gives every error the status of the service or one like it."""
    status = getattr(error, "status_code", None)
    return isinstance(status, int) and (status in PASSING_STATUS_CODES or status >= FIRST_SERVER_ERROR)


class LiteLLMModel:
    """A model behind LiteLLM, for example `ollama_chat/llama3.2:1b`; needs the extra `litellm`."""

    def __init__(
        self,
        model_name: str,
        completion: Callable[..., Any] | None = None,
        timeout_seconds: float = CALL_TIMEOUT_SECONDS,
        max_retries: int = MAX_RETRIES,
    ) -> None:
        """Choose the model.

        Args:
            model_name: Name of the model with the provider in front, as LiteLLM writes it.
            completion: The function to call; by default `litellm.completion`.
            timeout_seconds: Seconds before one try is given up; slow local models may need more.
            max_retries: Tries after the first one, for failures that pass.

        Raises:
            TypeError: If an argument has the wrong type.
            ValueError: If `model_name` is blank or a number is out of range.
        """
        self._model_name = check_text("model_name", model_name, may_be_blank=False)
        self._completion = _load_completion() if completion is None else completion
        if not callable(self._completion):
            raise TypeError("completion must be a function")
        self._timeout_seconds = check_seconds("timeout_seconds", timeout_seconds)
        self._max_retries = check_count("max_retries", max_retries, minimum=0)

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
        for retry_count in range(self._max_retries + 1):
            try:
                # LiteLLM retries for some providers only, so all tries are made here.
                completion = self._completion(**arguments, timeout=self._timeout_seconds, num_retries=0, max_retries=0)
            except Exception as error:
                if retry_count == self._max_retries or not _may_pass(error):
                    raise ModelCallError(f"{self._model_name} could not be called: {error}") from error
                time.sleep(FIRST_WAIT_SECONDS * 2**retry_count)
            else:
                break
        return read_completion(completion, self._model_name)
