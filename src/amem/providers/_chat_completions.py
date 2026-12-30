"""What the chat services have in common: the form of the question and the reading of the reply."""

from typing import Any

from amem.language.contracts import ModelReply, ModelRequest
from amem.notes.errors import ModelReplyError

__all__ = ["CALL_TIMEOUT_SECONDS", "MAX_RETRIES", "build_call_arguments", "read_completion"]

# Our choice: 60 seconds before one try is given up, so that a hanging service does not block the caller.
CALL_TIMEOUT_SECONDS = 60.0
# Our choice: 3 tries after the first one, because time-outs and rate limits often pass.
MAX_RETRIES = 3


def build_call_arguments(model_name: str, request: ModelRequest) -> dict[str, Any]:
    """Arguments of a chat completion that must follow the schema of a request.

    Args:
        model_name: Name of the model.
        request: The request.

    Returns:
        The model, the messages and the response format.

    Raises:
        TypeError: If `request` is not a `ModelRequest`.
    """
    if not isinstance(request, ModelRequest):
        raise TypeError(f"request must be a ModelRequest, not {type(request).__name__}")
    json_schema = {"name": request.step, "strict": True, "schema": dict(request.response_schema)}
    return {
        "model": model_name,
        # Our choice: the whole prompt is one user message, which every chat service accepts. The paper only prints
        # the text.
        "messages": [{"role": "user", "content": request.prompt}],
        "response_format": {"type": "json_schema", "json_schema": json_schema},
    }


def read_completion(completion: Any, model_name: str) -> ModelReply:
    """Take the text and the token counts out of a chat completion.

    Args:
        completion: The object the client returned.
        model_name: Name of the model, in case the service does not say.

    Returns:
        The reply.

    Raises:
        ModelReplyError: If there is no choice, or the reply is declined, filtered, cut off, empty or malformed.
    """
    usage = getattr(completion, "usage", None)
    input_tokens = getattr(usage, "prompt_tokens", None) or 0
    output_tokens = getattr(usage, "completion_tokens", None) or 0
    problem = _find_problem(completion)
    if problem:
        raise ModelReplyError(f"{model_name} gave no usable reply: {problem}", input_tokens, output_tokens)
    try:
        return ModelReply(
            text=completion.choices[0].message.content,
            model_name=getattr(completion, "model", None) or model_name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
    except (TypeError, ValueError) as error:
        raise ModelReplyError(f"the reply of {model_name} is malformed: {error}") from error


def _find_problem(completion: Any) -> str:
    """Say why a chat completion holds no usable text, or return an empty text."""
    choices = getattr(completion, "choices", None)
    if not choices:
        return "no choice"
    message = getattr(choices[0], "message", None)
    refusal = getattr(message, "refusal", None)
    if refusal:
        return f"declined: {refusal}"
    finish_reason = getattr(choices[0], "finish_reason", None)
    if finish_reason in ("length", "content_filter"):
        return f"incomplete: {finish_reason}"
    text = getattr(message, "content", None)
    if text is not None and not isinstance(text, str):
        return f"no text: {type(text).__name__}"
    return "" if (text or "").strip() else "empty"
