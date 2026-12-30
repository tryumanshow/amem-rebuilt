"""What the replies of link generation and memory evolution change in the notes (§3.2 and §3.3)."""

import logging
from collections.abc import Sequence
from dataclasses import replace

from amem.language.replies import EvolutionDecision
from amem.notes.note import Note
from amem.settings.config import NeighborUpdates

__all__ = ["evolve_notes", "link_notes"]

logger = logging.getLogger(__name__)

STRENGTHEN = "strengthen"
UPDATE_NEIGHBOR = "update_neighbor"


def link_notes(note: Note, neighbors: Sequence[Note], suggested_ids: Sequence[str]) -> tuple[Note, list[Note]]:
    """Link the new note with neighbors; both ends keep the link.

    Args:
        note: The new note.
        neighbors: The neighbors shown to the model.
        suggested_ids: Ids the model chose; ids that are not among the neighbors are left out.

    Returns:
        The new note and all neighbors, in the same order.
    """
    # Our choice: drop ids that the model was not shown, because they may belong to no note.
    chosen_ids = {neighbor.id for neighbor in neighbors} & set(suggested_ids)
    if unknown_ids := sorted(set(suggested_ids) - chosen_ids):
        logger.info("note %s: left out links to notes that were not shown: %s", note.id, unknown_ids)
    new_note = replace(note, links=_add_missing(note.links, [n.id for n in neighbors if n.id in chosen_ids]))
    changed = [
        # Our choice: store the link on the neighbor too. The paper calls related memories interconnected but does not
        # say where a link is kept.
        replace(neighbor, links=_add_missing(neighbor.links, [note.id])) if neighbor.id in chosen_ids else neighbor
        for neighbor in neighbors
    ]
    return new_note, changed


def evolve_notes(
    note: Note, neighbors: Sequence[Note], decision: EvolutionDecision, neighbor_updates: NeighborUpdates
) -> tuple[Note, list[Note]]:
    """Carry out an evolution decision (Eq. 7).

    Args:
        note: The new note.
        neighbors: Its neighbors, in the order in which the model saw them.
        decision: The reply of the model.
        neighbor_updates: What to do with update lists that do not have one entry per neighbor.

    Returns:
        The new note and all neighbors, in the same order; their embeddings are still the old ones.
    """
    changed = list(neighbors)
    if not decision.should_evolve:
        return note, changed
    # Our choice: `merge` and `prune` change nothing, because the prompt lists them and the paper never defines them.
    if ignored_actions := sorted(set(decision.actions) - {STRENGTHEN, UPDATE_NEIGHBOR}):
        logger.info("note %s: actions without a defined effect: %s", note.id, ignored_actions)
    if STRENGTHEN in decision.actions:
        note, changed = link_notes(note, changed, decision.suggested_connections)
        # Our choice: `tags_to_update` is for the new note, because the neighbors have a list of their own.
        note = replace(note, tags=tuple(decision.tags_to_update) or note.tags)
    if UPDATE_NEIGHBOR in decision.actions:
        is_complete = _check_lengths(note, len(changed), decision)
        if is_complete or neighbor_updates == "by_position":
            changed = [_update_neighbor(neighbor, position, decision) for position, neighbor in enumerate(changed)]
    return note, changed


def _check_lengths(note: Note, neighbor_count: int, decision: EvolutionDecision) -> bool:
    """Whether every list has one entry per neighbor or none at all; other lists leave a trace."""
    lengths = [
        len(entries)
        for entries in (
            decision.new_context_neighborhood,
            decision.new_tags_neighborhood,
            decision.new_keywords_neighborhood,
        )
        if entries
    ]
    is_complete = all(length == neighbor_count for length in lengths)
    if not is_complete:
        logger.warning("note %s: update lists of the lengths %s for %d neighbors", note.id, lengths, neighbor_count)
    return is_complete


def _update_neighbor(neighbor: Note, position: int, decision: EvolutionDecision) -> Note:
    """Take the entries of one neighbor; a missing or empty entry keeps the present one."""
    contexts = decision.new_context_neighborhood[position : position + 1]
    tags = decision.new_tags_neighborhood[position : position + 1]
    keywords = decision.new_keywords_neighborhood[position : position + 1]
    return replace(
        neighbor,
        # Our choice: a missing or empty entry keeps what the neighbor has. The paper does not say, and an empty text
        # would erase it.
        context=contexts[0] if contexts and contexts[0].strip() else neighbor.context,
        tags=tuple(tags[0]) if tags and tags[0] else neighbor.tags,
        keywords=tuple(keywords[0]) if keywords and keywords[0] else neighbor.keywords,
    )


def _add_missing(links: tuple[str, ...], note_ids: Sequence[str]) -> tuple[str, ...]:
    """Links followed by the ids that are not among them yet."""
    return tuple(dict.fromkeys((*links, *note_ids)))
