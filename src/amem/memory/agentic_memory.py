"""The memory: note construction, link generation, memory evolution and retrieval (§3)."""

import logging
import threading
from collections.abc import Sequence
from dataclasses import dataclass, replace
from time import perf_counter

import numpy as np
from numpy.typing import NDArray

from amem.language._encoding import encode_texts
from amem.language.contracts import LanguageModel, ModelReply, ModelRequest, Step, TextEncoder
from amem.language.prompts import analysis_prompt, answer_prompt, evolution_prompt, link_prompt
from amem.language.replies import (
    AnswerReply,
    EvolutionDecision,
    LinkDecision,
    NoteAnalysis,
    StepReply,
    parse_reply,
    response_schema,
)
from amem.memory._note_changes import evolve_notes, link_notes
from amem.memory._note_collection import NoteCollection
from amem.notes._checks import check_count, check_text
from amem.notes.errors import AmemError, EncoderError, ModelCallError, ModelReplyError, StoreConflictError, StoreError
from amem.notes.note import Note, embedding_text
from amem.notes.similarity import cosine_similarity
from amem.settings.config import DEFAULT_K, MemorySettings
from amem.stores.note_store import STORE_METHODS, InMemoryNoteStore, NoteStore

__all__ = ["AgenticMemory", "Answer", "RetrievedNote", "TokenUsage"]


logger = logging.getLogger(__name__)

# Our choice: an add starts again up to 10 times when others write to the store meanwhile. The paper does not
# say what happens then.
CONFLICT_RETRIES = 10
# Our choice: 100 failed adds keep the replies they already have, so that a retry does not pay for them again. The
# oldest is forgotten first.
UNFINISHED_ADD_LIMIT = 100


@dataclass(frozen=True)
class RetrievedNote:
    """A note that comes back for a query.

    Attributes:
        note: The note.
        similarity: Its cosine similarity with the query.
        is_linked: True if it comes through a link and not among the k most similar.
    """

    note: Note
    similarity: float
    is_linked: bool


@dataclass(frozen=True)
class Answer:
    """An answer and what it rests on.

    Attributes:
        text: The answer.
        retrieved: The notes shown to the model.
    """

    text: str
    retrieved: tuple[RetrievedNote, ...]


@dataclass(frozen=True)
class TokenUsage:
    """Model calls of one memory object so far, those with a rejected reply included.

    Attributes:
        calls: Number of calls.
        input_tokens: Tokens read.
        output_tokens: Tokens written.
    """

    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


def _choose_id(note_ids: Sequence[str], revision: int) -> str:
    """The next number, or the first one after it that no note has.

    The revision grows with every add, so that a new note does not take the id of a deleted one.
    """
    taken = set(note_ids)
    number = max(len(taken), revision) + 1
    while str(number) in taken:
        number += 1
    return str(number)


class AgenticMemory:
    """A memory that writes, links and rewrites its own notes. Safe to share between threads."""

    def __init__(
        self,
        model: LanguageModel,
        encoder: TextEncoder,
        store: NoteStore | None = None,
        settings: MemorySettings | None = None,
    ) -> None:
        """Open a memory on a store.

        Args:
            model: The language model of every step.
            encoder: The text encoder of notes and queries.
            store: Where the notes are; by default inside the process only.
            settings: Variant and number of neighbors; by default the full method with 10.

        Raises:
            StoreError: If the store holds vectors of another encoder.
        """
        if not callable(getattr(model, "complete", None)):
            raise TypeError("model must have the method complete")
        if not callable(getattr(encoder, "encode", None)):
            raise TypeError("encoder must have the method encode")
        if store is not None and not all(callable(getattr(store, name, None)) for name in STORE_METHODS):
            raise TypeError(f"store must have the methods {', '.join(STORE_METHODS)}")
        if settings is not None and not isinstance(settings, MemorySettings):
            raise TypeError(f"settings must be MemorySettings, not {type(settings).__name__}")
        self._encoder_name = check_text("encoder.name", getattr(encoder, "name", None), may_be_blank=False)
        self._model = model
        self._encoder = encoder
        self._store: NoteStore = InMemoryNoteStore() if store is None else store
        self._settings = settings or MemorySettings()
        self._usage = TokenUsage()
        self._unfinished: dict[tuple[str, str], dict[str, str]] = {}  # replies by interaction and prompt
        self._add_lock = threading.Lock()  # one add at a time: each one reads what the one before it wrote
        self._state_lock = threading.RLock()  # guards the collection and the usage, never held during a model call
        self._collection = self._load_collection()

    @property
    def notes(self) -> tuple[Note, ...]:
        """All notes as they stand, oldest first."""
        with self._state_lock:
            return self._refresh().notes

    @property
    def usage(self) -> TokenUsage:
        """Model calls and tokens of this object so far."""
        with self._state_lock:
            return self._usage

    def add(self, content: str, time: str) -> Note:
        """Store one interaction: construct its note, link it, and evolve its nearest notes.

        Nothing is stored if a step fails, so the same call can be made again. It then asks the model only for
        the replies that are missing. If another object or process writes to the store meanwhile, the note is
        compared with the notes as they are then.

        Args:
            content: The interaction as text.
            time: When it took place, as text.

        Returns:
            The new note as stored.

        Raises:
            TypeError: If `content` or `time` is not text.
            ValueError: If `content` is blank.
            ModelCallError: If the model cannot be called.
            ModelReplyError: If a reply cannot be read.
            EncoderError: If the encoder returns unusable vectors.
            StoreConflictError: If others write to the store again and again meanwhile.
        """
        check_text("content", content, may_be_blank=False)
        check_text("time", time)
        with self._add_lock:
            replies = self._unfinished.setdefault((content, time), {})
            while len(self._unfinished) > UNFINISHED_ADD_LIMIT:
                del self._unfinished[next(iter(self._unfinished))]
            for _ in range(CONFLICT_RETRIES):
                try:
                    note = self._try_add(content, time, replies)
                    break
                except StoreConflictError:
                    logger.info("the store changed during an add; starting again")
            else:
                note = self._try_add(content, time, replies)
            del self._unfinished[content, time]
            return note

    def delete(self, note_id: str) -> Note:
        """Remove a note and every link to it.

        What the note has already changed in the tags, keywords and context of other notes stays.

        Args:
            note_id: Id of the note.

        Returns:
            The removed note.

        Raises:
            TypeError: If `note_id` is not text.
            ValueError: If no note has this id.
            StoreConflictError: If others write to the store again and again meanwhile.
        """
        check_text("note_id", note_id, may_be_blank=False)
        for _ in range(CONFLICT_RETRIES):
            try:
                return self._try_delete(note_id)
            except StoreConflictError:
                logger.info("the store changed during a delete; starting again")
        return self._try_delete(note_id)

    def retrieve(self, query: str, k: int = DEFAULT_K) -> tuple[RetrievedNote, ...]:
        """Find the k notes most similar to a query, and the notes linked to them.

        Args:
            query: The query.
            k: How many notes to select by similarity; linked notes come on top.

        Returns:
            The k most similar notes, best first, then the notes directly linked to them.

        Raises:
            TypeError: If `query` is not text or `k` is not a whole number.
            ValueError: If `query` is blank or `k` is below 1.
            EncoderError: If the encoder returns unusable vectors.
        """
        check_text("query", query, may_be_blank=False)
        check_count("k", k)
        vector = self._encode_query(query)
        with self._state_lock:
            collection = self._refresh()
            return tuple(self._add_linked(collection, self._find_nearest(vector, k), vector, k))

    def answer(self, question: str, k: int = DEFAULT_K) -> Answer:
        """Answer a question from the retrieved notes.

        Args:
            question: The question.
            k: How many notes to select by similarity.

        Returns:
            The answer and the notes it rests on.

        Raises:
            TypeError: If `question` is not text or `k` is not a whole number.
            ValueError: If `question` is blank or `k` is below 1.
            ModelCallError: If the model cannot be called.
            ModelReplyError: If the reply cannot be read.
            EncoderError: If the encoder returns unusable vectors.
        """
        check_text("question", question, may_be_blank=False)
        retrieved = self.retrieve(question, k)
        with self._state_lock:
            note_ids = self._collection.note_ids
        prompt = answer_prompt(question, [hit.note for hit in retrieved])
        return Answer(self._ask("answer", prompt, note_ids, AnswerReply, {}).answer, retrieved)

    def _encode_query(self, query: str) -> NDArray[np.float32]:
        """The vector that is compared with the notes (Eq. 8)."""
        return encode_texts(self._encoder, [query])[0]

    def _add_linked(
        self, collection: NoteCollection, nearest: Sequence[tuple[Note, float]], vector: NDArray[np.float32], k: int
    ) -> list[RetrievedNote]:
        """The nearest notes, then every note linked to one of them (Figure 2); `k` does not limit the linked ones."""
        hits = [RetrievedNote(note, similarity, is_linked=False) for note, similarity in nearest]
        # Our choice: all linked notes, without a limit, because the paper names none. `open_memory` can set the limit
        # of the authors' code.
        linked = collection.list_linked([note for note, _ in nearest])
        return hits + [
            RetrievedNote(note, cosine_similarity(vector, note.embedding), is_linked=True) for note in linked
        ]

    def _try_add(self, content: str, time: str, replies: dict[str, str]) -> Note:
        """Run the steps on the notes as they stand and commit the outcome, if nobody else has written."""
        with self._state_lock:
            collection = self._refresh()
            note_ids, revision = collection.note_ids, collection.revision
        note = self._construct_note(content, time, _choose_id(note_ids, revision), note_ids, replies)
        note, changed_neighbors = self._link_and_evolve(note, note_ids, replies)
        changed = [*changed_neighbors, note]
        self._check_dimension(changed)
        new_revision = self._store.commit(changed, self._encoder_name, revision)
        with self._state_lock:
            if self._collection.revision == revision:
                self._collection.apply(changed, new_revision)
        return note

    def _try_delete(self, note_id: str) -> Note:
        """Remove a note from the store and the collection, if nobody else has written."""
        with self._state_lock:
            collection = self._refresh()
            notes_by_id = {note.id: note for note in collection.notes}
            if note_id not in notes_by_id:
                raise ValueError(f"note_id must be the id of a stored note, not {note_id!r}")
            removed = notes_by_id.pop(note_id)
            unlinked = {
                note.id: replace(note, links=tuple(link for link in note.links if link != note_id))
                for note in notes_by_id.values()
                if note_id in note.links
            }
            new_revision = self._store.commit(
                list(unlinked.values()), self._encoder_name, collection.revision, removed_ids=[note_id]
            )
            self._collection = NoteCollection(list((notes_by_id | unlinked).values()), new_revision)
            return removed

    def _check_dimension(self, notes: Sequence[Note]) -> None:
        """Refuse vectors that cannot be compared with the stored ones, before they reach the store."""
        with self._state_lock:
            dimensions = {note.embedding.size for note in (*notes, *self._collection.notes[:1])}
        if len(dimensions) > 1:
            raise EncoderError(f"{self._encoder_name} returned vectors of the lengths {sorted(dimensions)}")

    def _construct_note(
        self, content: str, time: str, note_id: str, note_ids: tuple[str, ...], replies: dict[str, str]
    ) -> Note:
        """Let the model write keywords, tags and context, and encode the note (Eq. 1 to 3)."""
        analysis = self._ask("analysis", analysis_prompt(content, time), note_ids, NoteAnalysis, replies)
        text = embedding_text(content, analysis.keywords, analysis.tags, analysis.context)
        return Note(
            id=note_id,
            content=content,
            time=time,
            keywords=tuple(analysis.keywords),
            tags=tuple(analysis.tags),
            context=analysis.context,
            embedding=encode_texts(self._encoder, [text])[0],
        )

    def _link_and_evolve(
        self, note: Note, note_ids: tuple[str, ...], replies: dict[str, str]
    ) -> tuple[Note, list[Note]]:
        """Generate links, then evolve the neighbors, as far as the variant does (Eq. 4 to 7).

        Returns:
            The new note and the neighbors that changed.
        """
        if not self._settings.has_links:
            return note, []
        with self._state_lock:
            neighbors = [neighbor for neighbor, _ in self._find_nearest(note.embedding, self._settings.neighbor_count)]
        if not neighbors:
            return note, []
        links = self._ask("link", link_prompt(note, neighbors), note_ids, LinkDecision, replies)
        new_note, new_neighbors = link_notes(note, neighbors, links.suggested_connections)
        if self._settings.has_evolution:
            # Our choice: one call for all neighbors. Eq. 7 makes one per neighbor, but the printed reply
            # has lists over all of them.
            prompt = evolution_prompt(new_note, new_neighbors)
            decision = self._ask("evolution", prompt, note_ids, EvolutionDecision, replies)
            new_note, new_neighbors = evolve_notes(new_note, new_neighbors, decision, self._settings.neighbor_updates)
            # Our choice: encode changed notes at once, so that the next search uses their new text. The paper does
            # not say when.
            new_note, *new_neighbors = self._encode_again([note, *neighbors], [new_note, *new_neighbors])
        return new_note, [new for old, new in zip(neighbors, new_neighbors, strict=True) if new != old]

    def _encode_again(self, before: Sequence[Note], after: Sequence[Note]) -> list[Note]:
        """Give every note whose text changed the embedding of its new text (Eq. 3)."""
        texts = {}
        for old, new in zip(before, after, strict=True):
            text = embedding_text(new.content, new.keywords, new.tags, new.context)
            if text != embedding_text(old.content, old.keywords, old.tags, old.context):
                texts[new.id] = text
        vectors = dict(zip(texts, encode_texts(self._encoder, list(texts.values())), strict=True)) if texts else {}
        return [replace(note, embedding=vectors[note.id]) if note.id in vectors else note for note in after]

    def _find_nearest(self, vector: NDArray[np.float32], k: int) -> list[tuple[Note, float]]:
        """Search the collection; a vector of another dimension is a fault of the encoder."""
        try:
            return self._collection.find_nearest(vector, k)
        except ValueError as error:
            raise EncoderError(f"{self._encoder_name} returned an unusable vector: {error}") from error

    def _ask[ReplyT: StepReply](
        self, step: Step, prompt: str, note_ids: tuple[str, ...], reply_type: type[ReplyT], replies: dict[str, str]
    ) -> ReplyT:
        """Call the model for one step, unless `replies` has its reply, and keep a reply that can be read."""
        if prompt in replies:
            return parse_reply(replies[prompt], reply_type)
        reply_text = self._call_model(step, prompt, note_ids, reply_type)
        parsed_reply = parse_reply(reply_text, reply_type)
        replies[prompt] = reply_text
        return parsed_reply

    def _call_model(self, step: Step, prompt: str, note_ids: tuple[str, ...], reply_type: type[StepReply]) -> str:
        """Call the model, count its tokens and return the text of its reply."""
        started = perf_counter()
        try:
            reply = self._model.complete(ModelRequest(step, prompt, note_ids, response_schema(reply_type)))
        except ModelReplyError as error:
            self._count_call(error.input_tokens, error.output_tokens)
            raise
        except AmemError:
            raise
        except Exception as error:
            raise ModelCallError(f"the model failed in the step {step}: {error}") from error
        if not isinstance(reply, ModelReply):
            raise ModelCallError(f"the model must return a ModelReply, not {type(reply).__name__}")
        self._count_call(reply.input_tokens, reply.output_tokens)
        logger.info(
            "step=%s model=%s input_tokens=%d output_tokens=%d seconds=%.3f",
            step,
            reply.model_name,
            reply.input_tokens,
            reply.output_tokens,
            perf_counter() - started,
        )
        return reply.text

    def _count_call(self, input_tokens: int, output_tokens: int) -> None:
        """Add one answered call to the usage."""
        with self._state_lock:
            self._usage = TokenUsage(
                self._usage.calls + 1,
                self._usage.input_tokens + input_tokens,
                self._usage.output_tokens + output_tokens,
            )

    def _refresh(self) -> NoteCollection:
        """Read the store again if another object or process has written to it."""
        if self._store.load_revision() != self._collection.revision:
            self._collection = self._load_collection()
        return self._collection

    def _load_collection(self) -> NoteCollection:
        """Read the store and refuse vectors of another encoder."""
        snapshot = self._store.load_snapshot()
        if snapshot.encoder_name and snapshot.encoder_name != self._encoder_name:
            raise StoreError(f"the store holds vectors of {snapshot.encoder_name!r}, not of {self._encoder_name!r}")
        return NoteCollection(snapshot.notes, snapshot.revision)
