"""What the authors' code does differently from the paper, in one place; `open_memory` chooses it.

The line numbers are those of github.com/WujiangXu/A-mem at the commit c3bb1ee, the last one before the paper's version.
The prompts are from there (MIT License, Copyright (c) 2025 Wujiang Xu, Zujie Liang, Kai Mei, Hang Gao, Juntao Tan,
Yongfeng Zhang), without their indentation.
"""

import logging
import threading
from collections.abc import Sequence
from dataclasses import replace

import numpy as np
from numpy.typing import NDArray

from amem.language._encoding import encode_texts
from amem.language.contracts import LanguageModel, TextEncoder
from amem.language.prompts import NOTE_CONSTRUCTION_PROMPT
from amem.language.replies import NoteAnalysis, StepReply, parse_reply
from amem.memory._note_collection import NoteCollection
from amem.memory.agentic_memory import CONFLICT_RETRIES, AgenticMemory, RetrievedNote
from amem.notes.errors import AmemError, ModelReplyError, StoreConflictError
from amem.notes.note import Note
from amem.notes.similarity import cosine_similarity
from amem.settings.config import MemorySettings
from amem.stores.note_store import NoteStore

__all__ = ["OfficialLinksMemory", "OfficialMemory"]

logger = logging.getLogger(__name__)

# [official] memory_layer.py:586
OFFICIAL_NEIGHBOR_COUNT = 5
# [official] memory_layer.py:508: embeddings are made again after so many evolutions.
OFFICIAL_EVOLUTIONS_PER_RENEWAL = 100

# [official] memory_layer.py:512
OFFICIAL_EVOLUTION_PROMPT = """\
You are an AI memory evolution agent responsible for managing and evolving a knowledge base.
Analyze the the new memory note according to keywords and context, also with their several nearest neighbors memory.
Make decisions about its evolution.

The new memory context:
{context}
content: {content}
keywords: {keywords}

The nearest neighbors memories:
{neighbors}

Based on this information, determine:
1. Should this memory be evolved? Consider its relationships with other memories.
2. What specific actions should be taken (strengthen, update_neighbor)?
2.1 If choose to strengthen the connection, which memory should it be connected to? \
Can you give the updated tags of this memory?
2.2 If choose to update_neighbor, you can update the context and tags of these memories based on the understanding \
of these memories. If the context and the tags are not updated, the new context and tags should be the same as the \
original ones. Generate the new context and tags in the sequential order of the input neighbors.
Tags should be determined by the content of these characteristic of these memories, \
which can be used to retrieve them later and categorize them.
Note that the length of new_tags_neighborhood must equal the number of input neighbors, \
and the length of new_context_neighborhood must equal the number of input neighbors.
The number of neighbors is {neighbor_count}.
Return your decision in JSON format with the following structure:
{{
"should_evolve": True or False,
"actions": ["strengthen", "update_neighbor"],
"suggested_connections": ["neighbor_memory_ids"],
"tags_to_update": ["tag_1",..."tag_n"],
"new_context_neighborhood": ["new context",...,"new context"],
"new_tags_neighborhood": [["tag_1",...,"tag_n"],...["tag_1",...,"tag_n"]],
}}"""

# [official] test_advanced.py:91
OFFICIAL_QUERY_PROMPT = """\
Given the following question, generate several keywords, using 'cosmos' as the separator.

Question: {question}

Format your response as a JSON object with a "keywords" field containing the selected text.

Example response format:
{{"keywords": "keyword1, keyword2, keyword3"}}"""


class OfficialEvolution(StepReply):
    """Reply of the one call that links and evolves; connections are positions of notes, oldest first."""

    should_evolve: bool
    actions: list[str]
    suggested_connections: list[int]
    tags_to_update: list[str]
    new_context_neighborhood: list[str]
    new_tags_neighborhood: list[list[str]]


class OfficialQuery(StepReply):
    """Reply with the words to search for."""

    keywords: str


class OfficialLinksMemory(AgenticMemory):
    """The paper's memory with the authors' limit on linked notes."""

    def _add_linked(
        self, collection: NoteCollection, nearest: Sequence[tuple[Note, float]], vector: NDArray[np.float32], k: int
    ) -> list[RetrievedNote]:
        """Each near note followed by the notes it points to, repeated ones too, until about k linked notes are there.

        [official] memory_layer.py:707: the limit is looked at after a note is written, and the next near note starts
        again, so that every near note brings one linked note even past the limit.
        """
        hits = []
        linked_count = 0
        for note, similarity in nearest:
            hits.append(RetrievedNote(note, similarity, is_linked=False))
            for linked in filter(None, map(collection.find, note.links)):
                hits.append(RetrievedNote(linked, cosine_similarity(vector, linked.embedding), is_linked=True))
                if linked_count >= k:
                    break
                linked_count += 1
        return hits


class OfficialMemory(OfficialLinksMemory):
    """The memory of the authors' code wherever it differs from the paper.

    Two things differ from their code on purpose. The prompt of an answer is the one of this package. And a link to a
    position without a note is dropped at once. Their code keeps the position and looks it up at every search: it may
    lead to a note that came later, a negative one counts from the last note, and one without a note is an error.
    """

    def __init__(self, model: LanguageModel, encoder: TextEncoder, store: NoteStore | None = None) -> None:
        """Open a memory on a store.

        Args:
            model: The language model of every step.
            encoder: The text encoder of notes and queries.
            store: Where the notes are; by default inside the process only.

        Raises:
            StoreError: If the store holds vectors of another encoder.
        """
        super().__init__(model, encoder, store, MemorySettings(neighbor_count=OFFICIAL_NEIGHBOR_COUNT))
        self._evolution_lock = threading.Lock()
        self._has_evolved = False
        self._evolution_count = 0  # of this object: the authors' code does not store it either

    def add(self, content: str, time: str) -> Note:
        """Store one interaction as `AgenticMemory.add` does; every hundredth evolution renews all embeddings.

        Args:
            content: The interaction as text.
            time: When it took place, as text.

        Returns:
            The new note as stored.
        """
        with self._evolution_lock:
            note = super().add(content, time)
            if self._has_evolved:
                self._evolution_count += 1
                if self._evolution_count % OFFICIAL_EVOLUTIONS_PER_RENEWAL == 0:
                    self._renew_embeddings()
            return note

    def _encode_query(self, query: str) -> NDArray[np.float32]:
        """Embed keywords that the model writes for the question, or its whole reply if that cannot be read.

        [official] test_advanced.py:121
        """
        with self._state_lock:
            note_ids = self._collection.note_ids
        reply_text = self._call_model("query", OFFICIAL_QUERY_PROMPT.format(question=query), note_ids, OfficialQuery)
        try:
            words = parse_reply(reply_text, OfficialQuery).keywords
        except ModelReplyError:
            words = reply_text.strip()
        return encode_texts(self._encoder, [words])[0]

    def _construct_note(
        self, content: str, time: str, note_id: str, note_ids: tuple[str, ...], replies: dict[str, str]
    ) -> Note:
        """Analyze the content without its time, and embed the parts in another order with labels.

        [official] memory_layer.py:190 and memory_layer.py:553
        """
        analysis = self._ask("analysis", f"{NOTE_CONSTRUCTION_PROMPT}\n{content}", note_ids, NoteAnalysis, replies)
        return Note(
            id=note_id,
            content=content,
            time=time,
            keywords=tuple(analysis.keywords),
            tags=tuple(analysis.tags),
            context=analysis.context,
            embedding=self._embed_labeled(content, analysis.context, analysis.keywords, analysis.tags),
        )

    def _embed_labeled(
        self, content: str, context: str, keywords: Sequence[str], tags: Sequence[str]
    ) -> NDArray[np.float32]:
        """Embed the parts of a new note with their labels."""
        text = f"content:{content} context:{context} keywords: {', '.join(keywords)} tags: {', '.join(tags)}"
        return encode_texts(self._encoder, [text])[0]

    def _link_and_evolve(
        self, note: Note, note_ids: tuple[str, ...], replies: dict[str, str]
    ) -> tuple[Note, list[Note]]:
        """Link and evolve in one call, also for the first note. New tags change the embedding of the new note only.

        [official] memory_layer.py:584

        Returns:
            The new note and the neighbors that changed.
        """
        vector = encode_texts(self._encoder, [note.content])[0]
        with self._state_lock:
            if self._collection.note_ids != note_ids:  # the positions in the prompt would name other notes
                raise StoreConflictError("another writer changed the notes while the new one was analyzed")
            neighbors = [neighbor for neighbor, _ in self._find_nearest(vector, OFFICIAL_NEIGHBOR_COUNT)]
        prompt = OFFICIAL_EVOLUTION_PROMPT.format(
            context=note.context,
            content=note.content,
            keywords=list(note.keywords),
            neighbors="".join(_render_neighbor(neighbor, note_ids.index(neighbor.id)) for neighbor in neighbors),
            neighbor_count=len(neighbors),
        )
        decision = self._ask("evolution", prompt, note_ids, OfficialEvolution, replies)
        self._has_evolved = decision.should_evolve
        if not decision.should_evolve:
            return note, []
        if "strengthen" in decision.actions:
            links = tuple(note_ids[i] for i in decision.suggested_connections if 0 <= i < len(note_ids))
            tags = tuple(decision.tags_to_update)
            embedding = self._embed_labeled(note.content, note.context, note.keywords, tags)
            note = replace(note, links=links, tags=tags, embedding=embedding)
        changed = _update_neighbors(neighbors, decision) if "update_neighbor" in decision.actions else []
        return note, changed

    def _renew_embeddings(self) -> None:
        """Embed all notes again, in a third order without labels. [official] memory_layer.py:580.

        The note that brought this about is stored already, so a failure leaves the old embeddings and is only logged.
        """
        for _ in range(CONFLICT_RETRIES):
            try:
                self._try_renew_embeddings()
                return
            except StoreConflictError:
                logger.info("the store changed while embeddings were made again; starting again")
            except AmemError as error:
                logger.warning("all notes keep their old embeddings: %s", error)
                return
        logger.warning("all notes keep their old embeddings: others write to the store again and again")

    def _try_renew_embeddings(self) -> None:
        """Embed and store all notes, if nobody else has written."""
        with self._state_lock:
            collection = self._refresh()
            notes, revision = collection.notes, collection.revision
        texts = [f"{n.content} , {n.context} {' '.join(n.keywords)} {' '.join(n.tags)}" for n in notes]
        vectors = encode_texts(self._encoder, texts)
        renewed = [replace(note, embedding=vector) for note, vector in zip(notes, vectors, strict=True)]
        new_revision = self._store.commit(renewed, self._encoder_name, revision)
        with self._state_lock:
            if self._collection.revision == revision:
                self._collection.apply(renewed, new_revision)


def _render_neighbor(note: Note, position: int) -> str:
    """One line about a neighbor. [official] memory_layer.py:690."""
    return (
        f"memory index:{position}\t talk start time:{note.time}\t memory content: {note.content}\t "
        f"memory context: {note.context}\t memory keywords: {list(note.keywords)}\t memory tags: {list(note.tags)}\n"
    )


def _update_neighbors(neighbors: Sequence[Note], decision: OfficialEvolution) -> list[Note]:
    """Neighbors with new tags, and with a new context if there is one. [official] memory_layer.py:660.

    Returns:
        The neighbors that got tags; one without an entry of tags stays as it is even if a context came for it.
    """
    contexts = decision.new_context_neighborhood
    return [
        replace(neighbor, tags=tuple(tags), context=contexts[i] if i < len(contexts) else neighbor.context)
        for i, (neighbor, tags) in enumerate(zip(neighbors, decision.new_tags_neighborhood, strict=False))
    ]
