"""Claude through the local command `claude -p`, for personal research."""

import json
import tempfile

from amem.language.contracts import ModelReply, ModelRequest
from amem.notes._checks import check_text
from amem.notes.errors import ModelCallError, ModelReplyError
from amem.providers._local_command import SHOWN_CHARACTERS, run_command

__all__ = ["ClaudeCodeModel"]

# With one of these set, the command would bill the API and not use the sign-in.
API_VARIABLES = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL")
# Without it the command opens every file that a stored text names as @path and sends the content to the model.
NO_ATTACHMENTS = {"CLAUDE_CODE_DISABLE_ATTACHMENTS": "1"}
# Claude Code is an agent. Here it only answers: no tools, no settings, no other servers, nothing saved.
ANSWER_ONLY = (
    "--print",
    *("--system-prompt", "Answer the request."),
    *("--tools", ""),
    *("--setting-sources", ""),
    "--strict-mcp-config",
    "--disable-slash-commands",
    "--no-session-persistence",
    *("--output-format", "json"),
)


class ClaudeCodeModel:
    """Asks the local command `claude` with the sign-in of whoever runs it. For personal research only.

    A product, a service or a request for somebody else needs the API:
    https://code.claude.com/docs/en/legal-and-compliance
    """

    def __init__(self, model_name: str, command: str = "claude") -> None:
        """Choose the model.

        Args:
            model_name: Name of the model, for example `claude-haiku-5-5`.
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
            ModelReplyError: If the reply does not hold an object of the schema.
        """
        if not isinstance(request, ModelRequest):
            raise TypeError(f"request must be a ModelRequest, not {type(request).__name__}")
        options = [
            *ANSWER_ONLY,
            "--model",
            self._model_name,
            "--json-schema",
            json.dumps(dict(request.response_schema)),
        ]
        with tempfile.TemporaryDirectory() as folder:
            done = run_command(self._command, options, request.prompt, folder, API_VARIABLES, NO_ATTACHMENTS)
        try:
            report = json.loads(done.stdout)
        except ValueError:
            report = None
        if not isinstance(report, dict) or done.returncode or report.get("is_error"):
            shown = report.get("result") if isinstance(report, dict) else done.stderr or done.stdout
            raise ModelCallError(f"claude failed for {self._model_name}: {str(shown)[:SHOWN_CHARACTERS]}")
        usage = report.get("usage") or {}
        read = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
        input_tokens, output_tokens = sum(usage.get(name) or 0 for name in read), usage.get("output_tokens") or 0
        reply = report.get("structured_output")
        if not isinstance(reply, dict):
            problem = f"{self._model_name} gave no reply in the asked form: {report.get('stop_reason')}"
            raise ModelReplyError(problem, input_tokens, output_tokens)
        return ModelReply(json.dumps(reply, ensure_ascii=False), self._model_name, input_tokens, output_tokens)
