"""Runs a command of this computer that answers with a model."""

import os
import shutil
import subprocess  # nosec B404
from collections.abc import Collection, Mapping, Sequence

from amem.notes.errors import ModelCallError

__all__ = ["SHOWN_CHARACTERS", "run_command"]

# Our choice: 300 seconds before a command is stopped, because it starts a program and may wait for its service.
COMMAND_TIMEOUT_SECONDS = 300.0
# Our choice: 300 characters of a failure go into the error, enough to see the reason without filling the log.
SHOWN_CHARACTERS = 300


def run_command(
    command_name: str,
    options: Sequence[str],
    prompt: str,
    folder: str,
    hidden_variables: Collection[str],
    extra_variables: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a command with the prompt on its standard input.

    Args:
        command_name: Name or path of the command.
        options: Its arguments.
        prompt: The prompt. It is no argument, because other users of the computer can read those.
        folder: Folder to run in; an empty one, so that the command finds no instructions of a project.
        hidden_variables: Environment variables the command must not see.
        extra_variables: Environment variables to set for it.

    Returns:
        The finished command, whether it failed or not.

    Raises:
        ModelCallError: If the command is missing, cannot be started or takes too long.
    """
    path = shutil.which(command_name)
    if path is None:
        raise ModelCallError(f"the command {command_name} is not installed")
    environment = {name: value for name, value in os.environ.items() if name not in hidden_variables}
    try:
        # The scan warns about every started program. This one gets no shell, and the prompt goes to standard input.
        return subprocess.run(  # nosec B603
            [path, *options],
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=COMMAND_TIMEOUT_SECONDS,
            cwd=folder,
            env={**environment, **(extra_variables or {})},
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise ModelCallError(f"{command_name} took longer than {COMMAND_TIMEOUT_SECONDS:g} seconds") from error
    except OSError as error:
        raise ModelCallError(f"{command_name} could not be started: {error}") from error
