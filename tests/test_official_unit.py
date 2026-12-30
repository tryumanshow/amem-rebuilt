"""The behaviour of the authors' code, chosen with `fidelity`; every test names what the paper's way does instead."""

import json
from typing import Any

import numpy as np
import pytest

from amem import MemorySettings, open_memory
from amem.language.contracts import ModelRequest
from amem.language.scripted import ScriptedModel, WordHashEncoder
from amem.memory.agentic_memory import AgenticMemory
from amem.metrics.official_scores import official_rouge_2
from amem.metrics.overlap import rouge_2
from amem.notes.errors import EncoderError, StoreConflictError
from amem.stores.note_store import InMemoryNoteStore

NO_CHANGE = {
    "should_evolve": False,
    "actions": [],
    "suggested_connections": [],
    "tags_to_update": [],
    "new_context_neighborhood": [],
    "new_tags_neighborhood": [],
}


def evolve(**changes: Any) -> dict[str, Any]:
    return NO_CHANGE | {"should_evolve": True} | changes


def make_model(*decisions: dict[str, Any], query_keywords: str = "", query_reply: str = "") -> ScriptedModel:
    """The decisions are given in turn, one per added note; notes after them change nothing."""
    left = list(decisions)

    def reply(request: ModelRequest) -> str:
        if request.step == "analysis":
            return json.dumps({"keywords": ["key"], "context": "said", "tags": ["talk"]})
        if request.step == "evolution":
            return json.dumps(left.pop(0) if left else NO_CHANGE)
        if request.step == "query":
            return query_reply or json.dumps({"keywords": query_keywords})
        return json.dumps({"answer": "an answer"})

    return ScriptedModel(reply)


def open_official(model: ScriptedModel, *contents: str) -> AgenticMemory:
    memory = open_memory(model, WordHashEncoder(), fidelity="official")
    for content in contents:
        memory.add(content, "noon")
    return memory


def prompts(model: ScriptedModel, step: str) -> list[str]:
    return [request.prompt for request in model.requests if request.step == step]


def strengthen(*positions: int) -> dict[str, Any]:
    return evolve(actions=["strengthen"], suggested_connections=list(positions), tags_to_update=["talk"])


def test_the_paper_is_the_default() -> None:
    model = make_model()
    memory = open_memory(model, WordHashEncoder(), settings=MemorySettings(neighbor_count=3))
    memory.add("red apple", "noon")
    assert type(memory) is AgenticMemory
    assert "talk start time:noon" in model.requests[0].prompt


def test_official_refuses_settings_it_does_not_know() -> None:
    with pytest.raises(ValueError, match="settings"):
        open_memory(make_model(), WordHashEncoder(), settings=MemorySettings(), fidelity="official")
    with pytest.raises(ValueError, match="fidelity must be one of paper, official_links, official"):
        open_memory(make_model(), WordHashEncoder(), fidelity="authors")  # type: ignore[arg-type]


def test_official_analysis_leaves_the_time_out() -> None:
    model = make_model()
    open_official(model, "red apple")
    assert prompts(model, "analysis")[0].endswith("Content for analysis:\nred apple")
    assert "noon" not in prompts(model, "analysis")[0]


def test_official_embedded_text_has_labels_and_the_context_first() -> None:
    memory = open_official(make_model(), "red apple")
    expected = WordHashEncoder().encode(["content:red apple context:said keywords: key tags: talk"])[0]
    np.testing.assert_array_equal(memory.notes[0].embedding, expected)


def test_official_neighbors_are_searched_by_content_and_are_five() -> None:
    texts: list[str] = []

    class Encoder(WordHashEncoder):
        def encode(self, texts_now):  # type: ignore[no-untyped-def]
            texts.extend(texts_now)
            return super().encode(texts_now)

    model = make_model()
    memory = open_memory(model, Encoder(), fidelity="official")
    for number in range(8):
        memory.add(f"apple {number}", "noon")
    assert "apple 7" in texts
    assert prompts(model, "evolution")[-1].count("memory index:") == 5


def test_official_links_and_evolution_are_one_call_and_the_first_note_is_asked_too() -> None:
    model = make_model(evolve(actions=["strengthen"], tags_to_update=["first"]))
    memory = open_official(model, "red apple", "red pear")
    assert [request.step for request in model.requests] == ["analysis", "evolution"] * 2
    assert memory.notes[0].tags == ("first",)


def test_official_evolution_prompt_asks_for_lists_of_the_right_length() -> None:
    model = make_model()
    open_official(model, "red apple", "red pear")
    prompt = prompts(model, "evolution")[1]
    assert "1. Should this memory be evolved?" in prompt
    assert "The number of neighbors is 1." in prompt
    assert "memory index:0\t talk start time:noon\t memory content: red apple" in prompt
    assert '"should_evolve": True or False' in prompt


def test_official_link_is_known_to_the_new_note_only_and_unknown_positions_are_dropped() -> None:
    memory = open_official(make_model(NO_CHANGE, strengthen(0, 99, -1)), "red apple", "red pear")
    assert [note.links for note in memory.notes] == [(), ("1",)]


def test_official_evolution_changes_context_and_tags_but_no_keywords_and_no_embedding() -> None:
    change = evolve(
        actions=["update_neighbor"],
        new_context_neighborhood=["fruit"],
        new_tags_neighborhood=[["food"]],
        new_keywords_neighborhood=[["other"]],
    )
    memory = open_official(make_model(), "red apple")
    before = memory.notes[0]
    memory = open_official(make_model(NO_CHANGE, change), "red apple", "red pear")
    after = memory.notes[0]
    assert (after.context, after.tags, after.keywords) == ("fruit", ("food",), ("key",))
    np.testing.assert_array_equal(after.embedding, before.embedding)


def test_official_empty_tags_replace_tags_and_a_neighbor_without_tags_stays() -> None:
    change = evolve(actions=["strengthen", "update_neighbor"], new_context_neighborhood=["fruit"])
    memory = open_official(make_model(NO_CHANGE, change), "red apple", "red pear")
    assert memory.notes[1].tags == ()
    assert (memory.notes[0].context, memory.notes[0].tags) == ("said", ("talk",))


def test_official_neighbor_with_tags_but_no_context_keeps_its_context() -> None:
    change = evolve(actions=["update_neighbor"], new_tags_neighborhood=[["food"], ["surplus"]])
    memory = open_official(make_model(NO_CHANGE, change), "red apple", "red pear")
    assert (memory.notes[0].context, memory.notes[0].tags) == ("said", ("food",))


def test_official_embeddings_are_made_again_after_a_hundred_evolutions() -> None:
    memory = open_official(make_model(*[evolve()] * 100), *[f"apple {number}" for number in range(99)])
    first = "content:apple 0 context:said keywords: key tags: talk"
    np.testing.assert_array_equal(memory.notes[0].embedding, WordHashEncoder().encode([first])[0])
    memory.add("apple 99", "noon")
    again = WordHashEncoder().encode(["apple 0 , said key talk"])[0]
    np.testing.assert_array_equal(memory.notes[0].embedding, again)
    np.testing.assert_array_equal(memory._collection.notes[0].embedding, again)


@pytest.mark.parametrize("error", [EncoderError("down"), StoreConflictError("busy")])
def test_official_note_is_kept_if_the_embeddings_cannot_be_made_again(
    error: Exception, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    store = InMemoryNoteStore()
    memory = open_memory(make_model(*[evolve()] * 100), WordHashEncoder(), store, fidelity="official")
    for number in range(99):
        memory.add(f"apple {number}", "noon")
    commit = store.commit

    def refuse_many(notes, *args, **options):  # type: ignore[no-untyped-def]
        if len(notes) > 50:
            raise error
        return commit(notes, *args, **options)

    monkeypatch.setattr(store, "commit", refuse_many)
    memory.add("apple 99", "noon")
    assert len(memory.notes) == 100
    assert "old embeddings" in caplog.text


def test_official_question_is_searched_by_the_keywords_of_the_model() -> None:
    model = make_model(query_keywords="blue whale")
    memory = open_official(model, "red apple", "blue whale")
    assert memory.answer("What is red?", k=1).retrieved[0].note.content == "blue whale"
    assert "Question: What is red?" in prompts(model, "query")[0]


def make_chain(fidelity: str) -> AgenticMemory:
    """Notes 1 to 6; the last one points to notes 1 to 4, note 5 points to note 6."""
    notes = AgenticMemory(make_model(), WordHashEncoder(), settings=MemorySettings("without_links_and_evolution"))
    for content in ("one", "two", "three", "four", "query five", "query query six"):
        notes.add(content, "noon")
    store = InMemoryNoteStore()
    from dataclasses import replace

    linked = [
        replace(note, links={"6": ("1", "2", "3", "4"), "5": ("6", "1")}.get(note.id, ())) for note in notes.notes
    ]
    store.commit(linked, WordHashEncoder.name, 0)
    return open_memory(make_model(query_keywords="query"), WordHashEncoder(), store, fidelity=fidelity)  # type: ignore[arg-type]


@pytest.mark.parametrize("fidelity", ["official_links", "official"])
@pytest.mark.parametrize(
    ("k", "expected"),
    [(1, ["6", "1", "2"]), (2, ["6", "1", "2", "3", "5", "6"]), (3, ["6", "1", "2", "3", "4", "5", "6"])],
)
def test_official_linked_notes_follow_their_note_and_stop_after_about_k(
    fidelity: str, k: int, expected: list[str]
) -> None:
    hits = make_chain(fidelity).retrieve("query", k)
    assert [hit.note.id for hit in hits][: len(expected)] == expected
    assert [hit.is_linked for hit in hits][:2] == [False, True]


def test_all_linked_notes_come_once_without_the_official_limit() -> None:
    assert [hit.note.id for hit in make_chain("paper").retrieve("query", 1)] == ["6", "1", "2", "3", "4"]


def test_official_links_change_nothing_else() -> None:
    model = make_model()
    memory = open_memory(model, WordHashEncoder(), fidelity="official_links", settings=MemorySettings(neighbor_count=3))
    memory.add("red apple", "noon")
    assert "talk start time:noon" in model.requests[0].prompt


def test_official_rouge_2_is_the_f_value_after_stemming() -> None:
    def cut(word: str) -> str:
        return word.removesuffix("s")

    assert official_rouge_2("He took up photography in October", "took up photography", cut) == pytest.approx(4 / 7)
    assert rouge_2("He took up photography in October", "took up photography") == 1
    assert official_rouge_2("grey cats", "grey cat", cut) == 1
    assert official_rouge_2("the is", "the i", cut) == 0  # words of up to three letters keep their form
    assert official_rouge_2("cat", "cat", cut) == 0


def test_official_new_note_is_embedded_with_its_updated_tags() -> None:
    memory = open_official(make_model(evolve(actions=["strengthen"], tags_to_update=["fruit"])), "red apple")
    expected = WordHashEncoder().encode(["content:red apple context:said keywords: key tags: fruit"])[0]
    np.testing.assert_array_equal(memory.notes[0].embedding, expected)


@pytest.mark.parametrize("reply", [" blue whale ", '["blue whale"]'])
def test_official_question_is_searched_by_the_raw_reply_if_it_cannot_be_read(reply: str) -> None:
    memory = open_official(make_model(query_reply=reply), "red apple", "blue whale")
    assert memory.retrieve("What is red?", k=1)[0].note.content == "blue whale"


def test_a_note_stored_during_the_analysis_makes_the_authors_way_start_again() -> None:
    store = InMemoryNoteStore()
    other = open_memory(make_model(), WordHashEncoder(), store, fidelity="official")
    other.add("red apple", "noon")
    plain_model = make_model()

    def reply(request: ModelRequest) -> str:
        if request.step == "analysis" and len(other.notes) == 1:
            other.add("blue sky", "noon")
            assert len(memory.notes) == 2  # reading brings the new note into this object
        return plain_model.complete(request).text

    model = ScriptedModel(reply)
    memory = open_memory(model, WordHashEncoder(), store, fidelity="official")
    memory.add("red pear", "noon")

    assert [note.content for note in memory.notes] == ["red apple", "blue sky", "red pear"]
    assert [request.step for request in model.requests] == ["analysis", "evolution"]


def test_official_search_has_one_k_for_every_question() -> None:
    model = make_model(query_keywords="apple")
    memory = open_official(model, *(f"apple {n}" for n in range(12)))

    assert len(memory.retrieve("Which fruit?")) == 10  # whatever the model or the category: Table 8 is not looked up
    assert len(memory.retrieve("Which fruit?", k=3)) == 3
