"""Opens a memory: the paper's way, or the way of the authors' code where the two differ."""

from typing import get_args

from amem.language.contracts import LanguageModel, TextEncoder
from amem.memory.agentic_memory import AgenticMemory
from amem.memory.official import OfficialLinksMemory, OfficialMemory
from amem.settings.config import Fidelity, MemorySettings
from amem.stores.note_store import NoteStore

__all__ = ["open_memory"]


def open_memory(
    model: LanguageModel,
    encoder: TextEncoder,
    store: NoteStore | None = None,
    settings: MemorySettings | None = None,
    fidelity: Fidelity = "paper",
) -> AgenticMemory:
    """Open a memory on a store.

    Args:
        model: The language model of every step.
        encoder: The text encoder of notes and queries.
        store: Where the notes are; by default inside the process only.
        settings: Variant and number of neighbors; the authors' code has no such settings.
        fidelity: `paper` follows the paper. `official_links` limits the linked notes that come with an answer to
            about k, as the authors' code does, and follows the paper in everything else. `official` does whatever
            the authors' code does differently from the paper.

    Returns:
        The memory.

    Raises:
        ValueError: If `fidelity` is unknown, or `official` is asked together with settings.
        StoreError: If the store holds vectors of another encoder.
    """
    if fidelity not in get_args(Fidelity):
        raise ValueError(f"fidelity must be one of {', '.join(get_args(Fidelity))}, not {fidelity!r}")
    if fidelity == "paper":
        return AgenticMemory(model, encoder, store, settings)
    if fidelity == "official_links":
        return OfficialLinksMemory(model, encoder, store, settings)
    if settings is not None:
        raise ValueError("settings must be left out with the fidelity official, because the authors' code has none")
    return OfficialMemory(model, encoder, store)
