"""`python -m amem.demo.conversation`: a short conversation through the whole memory, without a network."""

import json
import tempfile
from collections.abc import Callable
from pathlib import Path

from amem.language.contracts import ModelRequest
from amem.language.scripted import ScriptedModel, WordHashEncoder
from amem.memory.agentic_memory import AgenticMemory
from amem.metrics.overlap import f1_score
from amem.stores.sqlite_store import SqliteNoteStore

__all__ = ["REFERENCE", "main", "run_conversation"]

TURNS: tuple[tuple[str, str], ...] = (
    ("8:20 am on 14 November, 2023", "Speaker Nora says : I joined our club, and photography is all I think about."),
    (
        "7:05 pm on 23 November, 2023",
        "Speaker Emil says : My songs now mix a cello with bright electronic drum sounds.",
    ),
    ("6:45 pm on 5 December, 2023", "Speaker Nora says : My photography of the harbor won a small prize!"),
)
QUESTION: str = "Which hobby did Nora start?"
REFERENCE: str = "photography"

# What a language model would write, turn by turn.
ANALYSES = (
    {"keywords": ["photography", "hobby"], "context": "Nora has a new hobby.", "tags": ["hobby", "leisure"]},
    {"keywords": ["cello", "recording"], "context": "Emil records new sounds.", "tags": ["music", "sound"]},
    {"keywords": ["photography", "harbor", "prize"], "context": "Nora won a prize.", "tags": ["hobby", "success"]},
)


def _write_reply(request: ModelRequest) -> str:
    """Play the language model: link the two notes on photography and update the older one."""
    if request.step == "analysis":
        return json.dumps(ANALYSES[len(request.note_ids)])
    is_third_turn = len(request.note_ids) == len(TURNS) - 1
    if request.step == "link":
        return json.dumps({"suggested_connections": ["1"] if is_third_turn else []})
    if request.step == "evolution":
        # The new contexts are in the order of similarity; the older note on photography comes first.
        update = {
            "should_evolve": is_third_turn,
            "actions": ["update_neighbor"],
            "suggested_connections": [],
            "tags_to_update": [],
            "new_context_neighborhood": ["Nora's new hobby, which later won a prize."],
            "new_tags_neighborhood": [],
        }
        return json.dumps(update)
    return json.dumps({"answer": "photography"})


def run_conversation(open_memory: Callable[[], AgenticMemory]) -> str:
    """Store the conversation, ask the question in a memory opened anew, and print what happens.

    Args:
        open_memory: Opens a memory on one and the same store each time.

    Returns:
        The answer.

    Raises:
        TypeError: If `open_memory` is not a function.
    """
    if not callable(open_memory):
        raise TypeError("open_memory must be a function")
    memory = open_memory()
    for time, content in TURNS:
        memory.add(content, time)
    for note in memory.notes:
        print(f"note {note.id}: {note.content}\n  context: {note.context}\n  linked with: {list(note.links)}")
    answer = open_memory().answer(QUESTION, k=1)
    shown = ", ".join(f"{hit.note.id}{' (through a link)' if hit.is_linked else ''}" for hit in answer.retrieved)
    print(f"question: {QUESTION}\n  notes used: {shown}\n  answer: {answer.text}")
    print(f"  F1 against {REFERENCE!r}: {f1_score(answer.text, REFERENCE):.2f}")
    return answer.text


def main() -> None:
    """Run the conversation with scripted replies and a store in a file."""
    model = ScriptedModel(_write_reply)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "memory.db"
        run_conversation(lambda: AgenticMemory(model, WordHashEncoder(), SqliteNoteStore(path)))


if __name__ == "__main__":
    main()
