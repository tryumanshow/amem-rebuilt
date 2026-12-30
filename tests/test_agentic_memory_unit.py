import json
import threading
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from amem import AgenticMemory, MemorySettings, SqliteNoteStore
from amem.language.contracts import ModelReply, ModelRequest
from amem.language.prompts import EVOLUTION_KEYWORDS_INSTRUCTION, LINK_REPLY_INSTRUCTION, analysis_prompt
from amem.language.scripted import ScriptedModel, WordHashEncoder
from amem.memory.agentic_memory import TokenUsage
from amem.notes.errors import EncoderError, ModelCallError, ModelReplyError, StoreConflictError, StoreError
from amem.notes.note import Note
from amem.stores.note_store import InMemoryNoteStore

STILL = {"should_evolve": False}
# The fields that a decision to evolve cannot leave out, each without an effect.
NO_CHANGE: dict[str, Any] = {
    "actions": [],
    "suggested_connections": [],
    "tags_to_update": [],
    "new_context_neighborhood": [],
    "new_tags_neighborhood": [],
}


def make_model(link: Any = (), evolution: Any = STILL) -> ScriptedModel:
    """Keywords are the words of the content; links and evolution are fixed or computed from the request."""

    def reply(request: ModelRequest) -> str:
        if request.step == "analysis":
            words = request.prompt.rsplit("memory content: ", 1)[1].split()
            return json.dumps({"keywords": words, "context": "said " + words[0], "tags": ["talk"]})
        if request.step == "link":
            return json.dumps({"suggested_connections": list(link(request) if callable(link) else link)})
        if request.step == "evolution":
            return json.dumps(evolution(request) if callable(evolution) else evolution)
        return json.dumps({"answer": "an answer"})

    return ScriptedModel(reply)


def fill(memory: AgenticMemory, *contents: str) -> None:
    for content in contents:
        memory.add(content, "noon")


def test_order_of_steps_and_first_note_without_neighbors() -> None:
    model = make_model()
    fill(AgenticMemory(model, WordHashEncoder()), "red apple", "red pear")
    assert [request.step for request in model.requests] == ["analysis", "analysis", "link", "evolution"]
    assert [request.note_ids for request in model.requests] == [(), ("1",), ("1",), ("1",)]


def test_variants_leave_steps_out() -> None:
    for variant, steps in (("without_evolution", {"analysis", "link"}), ("without_links_and_evolution", {"analysis"})):
        model = make_model(link=["1"])
        settings = MemorySettings(variant=variant)  # type: ignore[arg-type]
        memory = AgenticMemory(model, WordHashEncoder(), settings=settings)
        fill(memory, "red apple", "red pear")
        assert {request.step for request in model.requests} == steps
        assert memory.notes[0].links == (("2",) if "link" in steps else ())


def test_links_on_both_ends_and_unknown_ids_dropped() -> None:
    memory = AgenticMemory(make_model(link=[1, "1", "77", "2"]), WordHashEncoder())
    fill(memory, "red apple", "red pear")
    assert [note.links for note in memory.notes] == [("2",), ("1",)]


def test_ids_outside_the_shown_neighbors_are_dropped() -> None:
    settings = MemorySettings(neighbor_count=1)
    memory = AgenticMemory(make_model(link=["1", "2"]), WordHashEncoder(), settings=settings)
    fill(memory, "red apple", "blue sky", "blue sea")
    assert memory.notes[2].links == ("2",)


def test_evolution_by_position_encodes_again() -> None:
    decision = {
        "should_evolve": True,
        "actions": ["strengthen", "update_neighbor"],
        "suggested_connections": ["1"],
        "tags_to_update": ["fruit"],
        "new_context_neighborhood": ["zebra stripes", ""],
        "new_tags_neighborhood": [["zoo"], []],
        "new_keywords_neighborhood": [["zebra"]],
    }
    model = make_model(evolution=lambda request: decision if len(request.note_ids) == 2 else STILL)
    memory = AgenticMemory(model, WordHashEncoder())
    fill(memory, "red apple", "blue sky", "red pear")
    first, second, third = memory.notes
    assert (first.context, first.tags, first.keywords, first.links) == ("zebra stripes", ("zoo",), ("zebra",), ("3",))
    assert (second.context, second.tags, second.keywords, second.links) == ("said blue", ("talk",), ("blue", "sky"), ())
    assert (third.tags, third.links) == (("fruit",), ("1",))
    assert memory.retrieve("zebra zoo stripes", 1)[0].note.id == "1"
    assert memory.retrieve("fruit", 1)[0].note.id == "3"


@pytest.mark.parametrize("actions", [["merge", "prune"], []])
def test_undefined_actions_change_nothing(actions: list[str]) -> None:
    decision = NO_CHANGE | {"should_evolve": True, "actions": actions, "suggested_connections": ["1"]}
    decision |= {"tags_to_update": ["x"], "new_context_neighborhood": ["x"], "new_tags_neighborhood": [["x"]]}
    memory = AgenticMemory(make_model(evolution=decision), WordHashEncoder())
    fill(memory, "red apple", "red pear")
    assert all(note.tags == ("talk",) and note.links == () for note in memory.notes)


def test_linked_notes_come_once_after_the_nearest() -> None:
    memory = AgenticMemory(make_model(link=lambda request: request.note_ids[:1]), WordHashEncoder())
    fill(memory, "red apple", "blue sky", "green grass")
    hits = memory.retrieve("blue sky", 1)
    assert [(hit.note.id, hit.is_linked) for hit in hits] == [("2", False), ("1", True)]
    assert [hit.note.id for hit in memory.retrieve("blue sky green grass", 2)][2:] == ["1"]
    assert AgenticMemory(make_model(), WordHashEncoder()).retrieve("x") == ()


def test_answer_shows_the_retrieved_notes_only() -> None:
    model = make_model()
    memory = AgenticMemory(model, WordHashEncoder())
    fill(memory, "red apple", "blue sky")
    answer = memory.answer("blue sky", 1)
    assert answer.text == "an answer"
    assert [hit.note.id for hit in answer.retrieved] == ["2"]
    assert "memory content: blue sky" in model.requests[-1].prompt
    assert "red apple" not in model.requests[-1].prompt
    assert memory.usage.calls == len(model.requests)
    assert memory.usage.input_tokens > 0


def test_file_is_read_again_by_another_object(tmp_path: Path) -> None:
    first = AgenticMemory(make_model(link=["1"]), WordHashEncoder(), SqliteNoteStore(tmp_path / "m.db"))
    second = AgenticMemory(make_model(), WordHashEncoder(), SqliteNoteStore(tmp_path / "m.db"))
    fill(first, "red apple", "red pear")
    assert second.notes == first.notes
    assert [hit.similarity for hit in second.retrieve("pear")] == [hit.similarity for hit in first.retrieve("pear")]
    fill(second, "blue sky")
    assert [note.id for note in first.notes] == ["1", "2", "3"]


def test_other_encoder_is_refused(tmp_path: Path) -> None:
    fill(AgenticMemory(make_model(), WordHashEncoder(), SqliteNoteStore(tmp_path / "m.db")), "red apple")
    other = WordHashEncoder()
    other.name = "other"
    with pytest.raises(StoreError, match="other"):
        AgenticMemory(make_model(), other, SqliteNoteStore(tmp_path / "m.db"))


def test_failed_add_stores_nothing_and_keeps_readable_replies() -> None:
    failures = [ConnectionError("down")]

    def link(request: ModelRequest) -> list[str]:
        if failures:
            raise failures.pop()
        return ["1"]

    model = make_model(link=link)
    memory = AgenticMemory(model, WordHashEncoder())
    fill(memory, "red apple")
    with pytest.raises(ModelCallError, match="down"):
        memory.add("red pear", "noon")
    assert len(memory.notes) == 1
    fill(memory, "red pear")
    assert [request.step for request in model.requests] == ["analysis", "analysis", "link", "link", "evolution"]
    fill(memory, "red pear")
    assert [request.step for request in model.requests][5:] == ["analysis", "link", "evolution"]


def test_unreadable_reply_stores_nothing() -> None:
    memory = AgenticMemory(ScriptedModel(lambda request: "sorry"), WordHashEncoder())
    with pytest.raises(ModelReplyError):
        memory.add("red apple", "noon")
    assert memory.notes == ()


def test_usage_counts_a_reply_that_the_provider_rejects() -> None:
    class RefusingModel:
        def complete(self, request: ModelRequest) -> ModelReply:
            raise ModelReplyError("declined", input_tokens=30, output_tokens=4)

    memory = AgenticMemory(RefusingModel(), WordHashEncoder())
    with pytest.raises(ModelReplyError, match="declined"):
        memory.add("red apple", "noon")
    assert memory.usage == TokenUsage(calls=1, input_tokens=30, output_tokens=4)


def test_write_by_another_object_during_an_add_starts_it_again() -> None:
    store = InMemoryNoteStore()
    other = AgenticMemory(make_model(), WordHashEncoder(), store)

    def link(request: ModelRequest) -> list[str]:
        if len(other.notes) == 1:
            other.add("blue sky", "noon")
        return []

    model = make_model(link=link)
    memory = AgenticMemory(model, WordHashEncoder(), store)
    fill(memory, "red apple", "red pear")
    assert [note.content for note in memory.notes] == ["red apple", "blue sky", "red pear"]
    assert [request.step for request in model.requests].count("analysis") == 2


def test_endless_conflicts_end_in_an_error() -> None:
    class BusyStore(InMemoryNoteStore):
        def commit(self, notes: Any, encoder_name: str, expected_revision: int) -> int:
            raise StoreConflictError("somebody was faster")

    memory = AgenticMemory(make_model(), WordHashEncoder(), BusyStore())
    with pytest.raises(StoreConflictError):
        memory.add("red apple", "noon")
    assert memory.notes == ()


@pytest.mark.parametrize("variant", ["full", "without_evolution", "without_links_and_evolution"])
def test_vectors_of_another_length_never_reach_the_store(variant: Any, tmp_path: Path) -> None:
    class SizedEncoder:
        name = "sized"

        def __init__(self, size: int) -> None:
            self.size = size

        def encode(self, texts: Any) -> list[list[float]]:
            return [[1.0] * self.size for _ in texts]

    settings = MemorySettings(variant=variant)
    path = tmp_path / "a.db"
    fill(AgenticMemory(make_model(), SizedEncoder(4), SqliteNoteStore(path), settings), "red apple")
    with pytest.raises(EncoderError):
        fill(AgenticMemory(make_model(), SizedEncoder(3), SqliteNoteStore(path), settings), "red pear")
    reopened = AgenticMemory(make_model(), SizedEncoder(4), SqliteNoteStore(path), settings)
    assert [note.content for note in reopened.notes] == ["red apple"]


def test_new_note_never_takes_the_id_of_an_old_one() -> None:
    store = InMemoryNoteStore()
    encoder = WordHashEncoder()
    vector = np.asarray(encoder.encode(["old"])[0], dtype=np.float32)
    store.commit([Note("2", "old", "noon", (), (), "", vector, links=("7",))], encoder.name, 0)
    memory = AgenticMemory(make_model(), encoder, store)
    fill(memory, "red apple")
    assert [(note.id, note.content) for note in memory.notes] == [("2", "old"), ("3", "red apple")]
    assert len(memory.retrieve("old", k=2)) == 2


def test_several_failed_adds_keep_their_replies() -> None:
    replies = {"link": "sorry"}
    working = make_model()
    model = ScriptedModel(lambda request: replies.get(request.step) or working.complete(request).text)
    memory = AgenticMemory(model, WordHashEncoder(), settings=MemorySettings(variant="without_evolution"))
    fill(memory, "red apple")
    for content in ("red pear", "red plum"):
        with pytest.raises(ModelReplyError):
            memory.add(content, "noon")
    replies.clear()
    model.requests.clear()
    fill(memory, "red pear")
    assert [request.step for request in model.requests] == ["link"]


def test_link_criteria_reach_the_model() -> None:
    model = make_model()
    fill(AgenticMemory(model, WordHashEncoder()), "red apple", "red pear")
    prompt = next(request.prompt for request in model.requests if request.step == "link")
    assert prompt.endswith(LINK_REPLY_INSTRUCTION)
    assert "based on their common attributes and similar contextual descriptions" in prompt


def test_neighbor_update_rules_reach_the_model() -> None:
    model = make_model()
    fill(AgenticMemory(model, WordHashEncoder()), "red apple", "red pear")
    prompt = next(request.prompt for request in model.requests if request.step == "evolution")
    assert prompt.endswith(EVOLUTION_KEYWORDS_INSTRUCTION)
    assert "should stay as it is" in prompt


def test_prompt_and_reply_of_note_construction() -> None:
    model = make_model()
    note = AgenticMemory(model, WordHashEncoder()).add("red apple", "noon")
    assert model.requests[0].prompt == analysis_prompt("red apple", "noon")
    assert (note.content, note.time, note.context) == ("red apple", "noon", "said red")
    assert (note.keywords, note.tags) == (("red", "apple"), ("talk",))


def test_uneven_update_lists_and_unknown_ids_leave_a_trace(caplog: pytest.LogCaptureFixture) -> None:
    update = {"should_evolve": True, "actions": ["update_neighbor"], "new_context_neighborhood": ["a", "b"]}
    evolution = NO_CHANGE | update
    caplog.set_level("INFO")
    fill(AgenticMemory(make_model(["99"], evolution), WordHashEncoder()), "red apple", "red pear")
    assert "99" in caplog.text
    assert "[2] for 1 neighbors" in caplog.text


def test_threads_lose_no_note() -> None:
    memory = AgenticMemory(make_model(link=lambda request: request.note_ids), WordHashEncoder())
    barrier = threading.Barrier(6)
    failures: list[BaseException] = []

    def work(number: int) -> None:
        try:
            barrier.wait()
            for turn in range(4):
                memory.add(f"word{number} turn{turn}", "noon")
                assert memory.retrieve(f"word{number} turn{turn}", 1)[0].note.content == f"word{number} turn{turn}"
        except BaseException as error:
            failures.append(error)

    threads = [threading.Thread(target=work, args=(number,)) for number in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not failures
    assert [note.id for note in memory.notes] == [str(number) for number in range(1, 25)]


@pytest.mark.parametrize(
    "vectors", [[], [[1.0], [1.0]], [[float("nan")]], [[[1.0]]], [["a"]], [[1e300]], None], ids=str
)
def test_unusable_vectors_are_an_error(vectors: Any) -> None:
    class BadEncoder:
        name = "bad"

        def encode(self, texts: Any) -> Any:
            return vectors

    memory = AgenticMemory(make_model(), BadEncoder())
    with np.errstate(over="ignore"), pytest.raises(EncoderError):
        memory.add("red apple", "noon")
    assert memory.notes == ()


def test_prod_validation_before_any_model_call() -> None:
    model = make_model()
    memory = AgenticMemory(model, WordHashEncoder())
    with pytest.raises(ValueError, match="content"):
        memory.add("  ", "noon")
    with pytest.raises(TypeError, match="time"):
        memory.add("x", None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="k "):
        memory.answer("x", 0)
    with pytest.raises(ValueError, match="query"):
        memory.retrieve("")
    with pytest.raises(TypeError, match="model"):
        AgenticMemory(None, WordHashEncoder())  # type: ignore[arg-type]
    assert model.requests == []


@pytest.mark.parametrize("in_file", [False, True])
def test_returned_notes_cannot_change_the_stored_vectors(in_file: bool, tmp_path: Path) -> None:
    store = SqliteNoteStore(tmp_path / "a.db") if in_file else InMemoryNoteStore()
    memory = AgenticMemory(make_model(), WordHashEncoder(), store)
    added = memory.add("red apple", "noon")
    before = added.embedding.copy()
    for note in (added, memory.notes[0], memory.retrieve("red")[0].note, store.load_snapshot().notes[0]):
        with pytest.raises(ValueError, match="read-only"):
            note.embedding[0] = 9.0
    np.testing.assert_array_equal(store.load_snapshot().notes[0].embedding, before)


def test_note_does_not_follow_the_array_it_was_made_from() -> None:
    vector = np.ones(2, dtype=np.float32)
    note = Note("1", "c", "noon", ("k",), ("g",), "about", vector)
    vector[0] = 9.0
    assert note.embedding.tolist() == [1.0, 1.0]


@pytest.mark.parametrize("in_file", [False, True])
def test_deleted_note_is_gone_with_every_link_to_it(in_file: bool, tmp_path: Path) -> None:
    store = SqliteNoteStore(tmp_path / "a.db") if in_file else InMemoryNoteStore()
    memory = AgenticMemory(make_model(link=lambda request: request.note_ids), WordHashEncoder(), store)
    fill(memory, "red apple", "blue sky", "green grass")
    other = AgenticMemory(make_model(), WordHashEncoder(), store)
    assert memory.delete("2").content == "blue sky"
    for opened in (memory, other, AgenticMemory(make_model(), WordHashEncoder(), store)):
        assert [(note.id, note.links) for note in opened.notes] == [("1", ("3",)), ("3", ("1",))]
        assert "2" not in [hit.note.id for hit in opened.retrieve("blue sky", 3)]


def test_id_of_a_deleted_note_is_not_given_again() -> None:
    memory = AgenticMemory(make_model(), WordHashEncoder())
    fill(memory, "red apple", "blue sky")
    memory.delete("2")
    assert memory.add("green grass", "noon").id not in {"1", "2"}


@pytest.mark.parametrize(("note_id", "error"), [("7", ValueError), (" ", ValueError), (1, TypeError)])
def test_delete_names_an_id_it_cannot_use(note_id: Any, error: type[Exception]) -> None:
    memory = AgenticMemory(make_model(), WordHashEncoder())
    fill(memory, "red apple")
    with pytest.raises(error, match="note_id"):
        memory.delete(note_id)
    assert len(memory.notes) == 1


def test_delete_during_an_add_starts_the_add_again() -> None:
    memory: AgenticMemory

    def link(request: ModelRequest) -> list[str]:
        if request.note_ids == ("1", "2"):
            memory.delete("1")
        return list(request.note_ids)

    memory = AgenticMemory(make_model(link=link), WordHashEncoder())
    fill(memory, "red apple", "red pear", "red cherry")
    assert [note.content for note in memory.notes] == ["red pear", "red cherry"]
    first, second = memory.notes
    assert (first.links, second.links) == ((second.id,), (first.id,))


def test_delete_starts_again_when_others_write() -> None:
    class BusyStore(InMemoryNoteStore):
        busy = 0

        def commit(self, *args: Any, **options: Any) -> int:
            if self.busy:
                self.busy -= 1
                raise StoreConflictError("busy")
            return super().commit(*args, **options)

    store = BusyStore()
    memory = AgenticMemory(make_model(), WordHashEncoder(), store)
    fill(memory, "red apple")
    store.busy = 2
    memory.delete("1")
    assert memory.notes == ()


@pytest.mark.parametrize(
    ("entries", "by_position", "complete_only"),
    [
        (["one"], "one", "said red"),
        (["one", "two"], "one", "one"),
        (["one", "two", "three"], "one", "said red"),
        ([], "said red", "said red"),
    ],
)
def test_update_lists_of_another_length(entries: list[str], by_position: str, complete_only: str) -> None:
    update = {"should_evolve": True, "actions": ["update_neighbor"], "new_context_neighborhood": entries}
    decision = NO_CHANGE | update
    for choice, expected in (("by_position", by_position), ("complete_only", complete_only)):
        model = make_model(evolution=lambda request: decision if len(request.note_ids) == 2 else STILL)
        settings = MemorySettings(neighbor_updates=choice)  # type: ignore[arg-type]
        memory = AgenticMemory(model, WordHashEncoder(), settings=settings)
        fill(memory, "red apple", "blue sky", "red pear")
        assert memory.notes[0].context == expected
    assert MemorySettings().neighbor_updates == "by_position"
    with pytest.raises(ValueError, match="neighbor_updates"):
        MemorySettings(neighbor_updates="sometimes")  # type: ignore[arg-type]
