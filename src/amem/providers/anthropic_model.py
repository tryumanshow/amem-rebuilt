"""Claude through the Claude API, with its structured outputs."""

from typing import Any

from amem.language.contracts import ModelReply, ModelRequest
from amem.notes._checks import check_text
from amem.notes.errors import ModelCallError, ModelReplyError
from amem.providers._chat_completions import CALL_TIMEOUT_SECONDS, MAX_RETRIES

__all__ = ["AnthropicModel"]

# Our choice: 16,000 tokens leave room for a long reply. The service wants a limit with every request.
MAX_OUTPUT_TOKENS = 16_000


def _make_client() -> Any:
    """Client of the installed library with a time limit and repeated tries."""
    try:
        import anthropic
    except ImportError as error:
        raise ModelCallError("install the extra: pip install 'amem[anthropic]'") from error
    return anthropic.Anthropic(timeout=CALL_TIMEOUT_SECONDS, max_retries=MAX_RETRIES)


class AnthropicModel:
    """A Claude model behind the Claude API; needs the extra `anthropic`."""

    def __init__(self, model_name: str, client: Any = None) -> None:
        """Choose the model.

        Args:
            model_name: Name of the model, for example `claude-haiku-5-5`.
            client: An `anthropic.Anthropic` client; by default one that finds its credentials by itself, such as
                `ANTHROPIC_API_KEY`, with a time limit and repeated tries after passing failures.
        """
        self._model_name = check_text("model_name", model_name, may_be_blank=False)
        self._client = _make_client() if client is None else client
        if not hasattr(self._client, "messages"):
            raise TypeError("client must be an anthropic.Anthropic client")

    def complete(self, request: ModelRequest) -> ModelReply:
        """Send the prompt and ask for the schema of the request.

        Args:
            request: The request.

        Returns:
            The reply with its token counts.

        Raises:
            ModelCallError: If the service cannot be reached or refuses the request.
            ModelReplyError: If the model declines, or the reply is empty, cut off or not in the schema.
        """
        if not isinstance(request, ModelRequest):
            raise TypeError(f"request must be a ModelRequest, not {type(request).__name__}")
        try:
            message = self._client.messages.create(
                model=self._model_name,
                max_tokens=MAX_OUTPUT_TOKENS,
                # Our choice: the whole prompt is one user message, which every chat service accepts. The paper only
                # prints the text.
                messages=[{"role": "user", "content": request.prompt}],
                output_config={"format": {"type": "json_schema", "schema": dict(request.response_schema)}},
            )
        except Exception as error:
            raise ModelCallError(f"{self._model_name} could not be called: {error}") from error
        text = "".join(block.text for block in message.content if block.type == "text")
        usage = message.usage
        cached_tokens = (usage.cache_creation_input_tokens or 0) + (usage.cache_read_input_tokens or 0)
        input_tokens = usage.input_tokens + cached_tokens
        if message.stop_reason != "end_turn" or not text.strip():
            problem = f"{self._model_name} gave no complete reply: {message.stop_reason}"
            raise ModelReplyError(problem, input_tokens, usage.output_tokens)
        return ModelReply(text, message.model, input_tokens, usage.output_tokens)
