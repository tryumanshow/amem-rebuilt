"""Two functions for any agent: `recall` before an answer and `store` after it."""

from datetime import UTC, datetime
from pathlib import Path

from amem import AgenticMemory, SqliteNoteStore
from amem.providers.openai_model import OpenAIModel
from amem.providers.sentence_encoder import SentenceEncoder


def open_agent_memory(file: Path) -> AgenticMemory:
    """Open the memory in a file, which keeps it after a restart. Choose your own model here."""
    return AgenticMemory(OpenAIModel("gpt-4o-mini"), SentenceEncoder(), SqliteNoteStore(file))


def recall(memory: AgenticMemory, question: str, max_characters: int = 8000) -> str:
    """Find what to put into the prompt. It calls no language model.

    The notes come best first, and those over the limit are left out: a note brings all its linked notes along.
    """
    lines: list[str] = []
    for found in memory.retrieve(question):
        line = f"- {found.note.time}: {found.note.content}"
        if sum(map(len, lines)) + len(lines) + len(line) > max_characters:
            break
        lines.append(line)
    return "\n".join(lines)


def store(memory: AgenticMemory, question: str, answer: str) -> None:
    """Remember one turn. It calls the language model up to 3 times, so do not let the user wait for it."""
    memory.add(f"User: {question}\nAssistant: {answer}", time=f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC")
