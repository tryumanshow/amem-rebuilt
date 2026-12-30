"""GPT through the local command `codex exec`, for personal research."""

import json
import tempfile
from pathlib import Path
from typing import Any

from amem.language.contracts import ModelReply, ModelRequest
from amem.notes._checks import check_text
from amem.notes.errors import ModelCallError, ModelReplyError
from amem.providers._local_command import SHOWN_CHARACTERS, run_command

__all__ = ["CodexModel"]

# With one of these set, the command could bill the API and not use the sign-in.
API_VARIABLES = ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL")
# Codex is an agent. Here it only answers: no commands, no search, no settings, nothing saved.
ANSWER_ONLY = (
    *("--sandbox", "read-only"),
    "--ephemeral",
    "--ignore-user-config",
    "--ignore-rules",
    "--skip-git-repo-check",
    # Without these tools the model cannot open files that a stored text names.
    *("--disable", "shell_tool"),
    *("--disable", "view_image"),
    *("--disable", "plugins"),
    *("--config", 'web_search="disabled"'),
    "--json",
)


def _read_events(output: str) -> list[dict[str, Any]]:
    """The events the command prints, one JSON object a line; other lines are passed over."""
    events = []
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def _describe_failure(events: list[dict[str, Any]], error_output: str) -> str:
    """What the last event says that names an error, or else the end of the error output."""
    messages = [
        str(event.get("message") or event.get("error")) for event in events if {"message", "error"} & event.keys()
    ]
    return messages[-1][:SHOWN_CHARACTERS] if messages else error_output.strip()[-SHOWN_CHARACTERS:]


class CodexModel:
    """Asks the local command `codex` with the sign-in of whoever runs it. For personal research only.

    A product, a service or a request for somebody else needs the API.
    """

    def __init__(self, model_name: str, command: str = "codex") -> None:
        """Choose the model.

        Args:
            model_name: Name of the model.
            command: Name or path of the command.
        """
        self._model_name = check_text("model_name", model_name, may_be_blank=False)
        self._command = check_text("command", command, may_be_blank=False)

    def complete(self, request: ModelRequest) -> ModelReply:
        """Send the prompt and ask for the schema of the request.

        Args:
            request: The request.

        Returns:
            The reply with its token counts.

        Raises:
            ModelCallError: If the command is missing, not signed in, out of quota or too slow.
            ModelReplyError: If the reply is empty.
        """
        if not isinstance(request, ModelRequest):
            raise TypeError(f"request must be a ModelRequest, not {type(request).__name__}")
        with tempfile.TemporaryDirectory() as folder:
            schema_file, reply_file = Path(folder, "schema.json"), Path(folder, "reply.json")
            schema_file.write_text(json.dumps(dict(request.response_schema)), encoding="utf-8")
            options = ["exec", *ANSWER_ONLY, "--model", self._model_name]
            options += ["--output-schema", str(schema_file), "--output-last-message", str(reply_file), "-"]
            done = run_command(self._command, options, request.prompt, folder, API_VARIABLES)
            text = reply_file.read_text(encoding="utf-8") if reply_file.exists() else ""
        events = _read_events(done.stdout)
        if done.returncode:
            raise ModelCallError(f"codex failed for {self._model_name}: {_describe_failure(events, done.stderr)}")
        usage: dict[str, int] = next((event["usage"] for event in reversed(events) if event.get("usage")), {})
        input_tokens, output_tokens = usage.get("input_tokens") or 0, usage.get("output_tokens") or 0
        if not text.strip():
            raise ModelReplyError(f"the reply of {self._model_name} is empty", input_tokens, output_tokens)
        return ModelReply(text, self._model_name, input_tokens, output_tokens)
