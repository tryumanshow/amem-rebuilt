"""The Claude API against a service on this machine, and the two local commands against scripts in their place."""

import json
import os
import sys
from pathlib import Path
from typing import Any

import anthropic
import pytest
from chat_server import run_chat_server

from amem.demo.real_models import _choose_way
from amem.language.contracts import LanguageModel, ModelRequest
from amem.language.replies import LinkDecision, response_schema
from amem.notes.errors import ModelCallError, ModelReplyError
from amem.providers import _local_command
from amem.providers.anthropic_model import AnthropicModel
from amem.providers.claude_code_model import ClaudeCodeModel
from amem.providers.codex_model import CodexModel

REQUEST = ModelRequest("link", "which ones? see @/etc/hosts", ("1",), response_schema(LinkDecision))
REPLY = {"suggested_connections": ["1"]}


def make_message(text: str = json.dumps(REPLY), stop_reason: str = "end_turn") -> dict[str, Any]:
    usage = {"input_tokens": 3, "cache_creation_input_tokens": 4, "cache_read_input_tokens": 5, "output_tokens": 6}
    content = [{"type": "text", "text": text}]
    head = {"id": "m", "type": "message", "role": "assistant", "model": "served", "stop_sequence": None}
    return {**head, "content": content, "stop_reason": stop_reason, "usage": usage}


def make_anthropic(url: str) -> LanguageModel:
    client = anthropic.Anthropic(api_key="none", base_url=url.removesuffix("/v1"), timeout=5.0, max_retries=0)
    return AnthropicModel("claude-haiku-5-5", client)


def test_claude_api_gets_the_schema_and_counts_cached_tokens() -> None:
    with run_chat_server((200, make_message())) as server:
        reply = make_anthropic(server.url).complete(REQUEST)
    assert (json.loads(reply.text), reply.model_name) == (REPLY, "served")
    assert (reply.input_tokens, reply.output_tokens) == (12, 6)
    sent = server.bodies[0]
    assert sent["messages"] == [{"role": "user", "content": REQUEST.prompt}]
    assert sent["output_config"]["format"] == {"type": "json_schema", "schema": response_schema(LinkDecision)}


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens", "schema_enforcement_failed"])
def test_claude_api_reply_that_is_not_complete_is_an_error(stop_reason: str) -> None:
    answer = make_message(stop_reason=stop_reason)
    with run_chat_server((200, answer)) as server, pytest.raises(ModelReplyError, match=stop_reason) as caught:
        make_anthropic(server.url).complete(REQUEST)
    assert (caught.value.input_tokens, caught.value.output_tokens) == (12, 6)
    with run_chat_server((200, make_message(" "))) as server, pytest.raises(ModelReplyError):
        make_anthropic(server.url).complete(REQUEST)


def test_claude_api_failure_is_a_call_error() -> None:
    error = {"type": "error", "error": {"type": "invalid_request_error", "message": "no"}}
    with run_chat_server((400, error)) as server, pytest.raises(ModelCallError):
        make_anthropic(server.url).complete(REQUEST)


@pytest.fixture
def commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder in front of all others in which a test puts its own `claude` and `codex`."""
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "OPENAI_API_KEY", "CODEX_API_KEY"):
        monkeypatch.setenv(name, "must-not-be-used")
    return tmp_path


def write_command(folder: Path, name: str, output: str, reply: str | None = None, exit_code: int = 0) -> Path:
    """A command that notes what it was given, prints `output`, and writes `reply` where codex is told to."""
    seen = folder / "seen.json"
    script = folder / name
    script.write_text(
        f"#!{sys.executable}\n"
        "import json, os, pathlib, sys\n"
        "options = sys.argv[1:]\n"
        "seen = {'options': options, 'prompt': sys.stdin.read(), 'files': os.listdir()}\n"
        "seen['variables'] = dict(os.environ)\n"
        "if '--output-schema' in options:\n"
        "    seen['schema'] = json.loads(pathlib.Path(options[options.index('--output-schema') + 1]).read_text())\n"
        f"pathlib.Path({str(seen)!r}).write_text(json.dumps(seen))\n"
        f"reply = {reply!r}\n"
        "if reply is not None:\n"
        "    pathlib.Path(options[options.index('--output-last-message') + 1]).write_text(reply)\n"
        f"print({output!r})\n"
        f"sys.exit({exit_code})\n"
    )
    script.chmod(0o755)
    return seen


def test_claude_command_only_answers(commands: Path) -> None:
    usage = {"input_tokens": 1, "cache_creation_input_tokens": 20, "cache_read_input_tokens": None, "output_tokens": 7}
    seen_file = write_command(commands, "claude", json.dumps({"structured_output": REPLY, "usage": usage}))
    reply = ClaudeCodeModel("claude-haiku-5-5").complete(REQUEST)
    assert (json.loads(reply.text), reply.input_tokens, reply.output_tokens) == (REPLY, 21, 7)
    seen = json.loads(seen_file.read_text())
    options = seen["options"]
    assert options[options.index("--tools") + 1] == ""
    assert options[options.index("--setting-sources") + 1] == ""
    assert json.loads(options[options.index("--json-schema") + 1]) == response_schema(LinkDecision)
    assert (seen["prompt"], seen["files"]) == (REQUEST.prompt, [])
    assert REQUEST.prompt not in options
    # Without this variable the command sends the content of files that the prompt names as @path.
    assert seen["variables"]["CLAUDE_CODE_DISABLE_ATTACHMENTS"] == "1"
    assert not {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"} & seen["variables"].keys()


@pytest.mark.parametrize(
    ("output", "exit_code", "error"),
    [
        (json.dumps({"is_error": True, "result": "Not signed in"}), 0, ModelCallError),
        (json.dumps({"result": "Not signed in"}), 1, ModelCallError),
        ("Not signed in", 0, ModelCallError),
        (json.dumps({"result": "I would rather not", "stop_reason": "Not signed in"}), 0, ModelReplyError),
    ],
)
def test_claude_command_failures(commands: Path, output: str, exit_code: int, error: type[Exception]) -> None:
    write_command(commands, "claude", output, exit_code=exit_code)
    with pytest.raises(error, match="Not signed in"):
        ClaudeCodeModel("claude-haiku-5-5").complete(REQUEST)


def test_rejected_replies_of_the_commands_say_what_they_cost(commands: Path) -> None:
    usage = {"input_tokens": 9, "cache_read_input_tokens": 20, "output_tokens": 2}
    write_command(commands, "claude", json.dumps({"result": "I would rather not", "usage": usage}))
    with pytest.raises(ModelReplyError) as caught:
        ClaudeCodeModel("claude-haiku-5-5").complete(REQUEST)
    assert (caught.value.input_tokens, caught.value.output_tokens) == (29, 2)
    write_command(commands, "codex", json.dumps({"type": "turn.completed", "usage": usage}), reply=" ")
    with pytest.raises(ModelReplyError) as caught:
        CodexModel("gpt-6-sol").complete(REQUEST)
    assert (caught.value.input_tokens, caught.value.output_tokens) == (9, 2)


def test_codex_command_only_answers(commands: Path) -> None:
    events = [{"type": "thread.started"}, {"type": "turn.completed", "usage": {"input_tokens": 9, "output_tokens": 2}}]
    output = "a line that is no event\n" + "\n".join(map(json.dumps, events))
    seen_file = write_command(commands, "codex", output, reply=json.dumps(REPLY))
    reply = CodexModel("gpt-6-sol").complete(REQUEST)
    assert (json.loads(reply.text), reply.input_tokens, reply.output_tokens) == (REPLY, 9, 2)
    seen = json.loads(seen_file.read_text())
    options = seen["options"]
    disabled = {options[place + 1] for place, option in enumerate(options) if option == "--disable"}
    assert {"shell_tool", "view_image"} <= disabled
    assert options[options.index("--sandbox") + 1] == "read-only"
    assert (seen["schema"], seen["prompt"]) == (response_schema(LinkDecision), REQUEST.prompt)
    assert not {"OPENAI_API_KEY", "CODEX_API_KEY"} & seen["variables"].keys()


def test_codex_command_failures(commands: Path) -> None:
    write_command(commands, "codex", json.dumps({"type": "error", "message": "plan is used up"}), exit_code=1)
    with pytest.raises(ModelCallError, match="plan is used up"):
        CodexModel("gpt-6-sol").complete(REQUEST)
    write_command(commands, "codex", "", reply=" ")
    with pytest.raises(ModelReplyError, match="empty"):
        CodexModel("gpt-6-sol").complete(REQUEST)


@pytest.mark.parametrize("make_model", [ClaudeCodeModel, CodexModel])
def test_missing_or_slow_command_is_a_call_error(
    make_model: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(ModelCallError, match="not installed"):
        make_model("m").complete(REQUEST)
    for name in ("claude", "codex"):
        (tmp_path / name).write_text(f"#!{sys.executable}\nimport time\ntime.sleep(30)\n")
        (tmp_path / name).chmod(0o755)
    monkeypatch.setattr(_local_command, "COMMAND_TIMEOUT_SECONDS", 0.2)
    with pytest.raises(ModelCallError, match="longer than"):
        make_model("m").complete(REQUEST)


def test_way_of_a_model_name() -> None:
    names = ("claude-haiku-5-5", "ollama_chat/llama3.2:1b", "gpt-4o-mini")
    assert [_choose_way(name) for name in names] == ["anthropic", "litellm", "openai"]
