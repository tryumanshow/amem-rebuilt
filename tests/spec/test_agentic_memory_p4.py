"""Spec tests: links, evolution and retrieval through the memory object."""

import pytest
from helpers_agentic_memory_p4 import (
    ANALYSIS,
    AxisEncoder,
    make_memory,
    make_note,
    note_by_id,
    prompt_of,
    scripted_model,
)
from hypothesis import given
from hypothesis import strategies as st

UPDATE = {
    "should_evolve": True,
    "actions": ["update_neighbor"],
    "new_context_neighborhood": ["evolved context"],
    "new_tags_neighborhood": [["evolved-tag", "second-tag"]],
    "new_keywords_neighborhood": [["evolved-key"]],
}
# Cosine with the query "music": 1.0, 0.8, 0.6, 0.0, -1.0; stored in another order.
GRADED = {
    "gamma": (3, 4, 0, 0),
    "alpha": (2, 0, 0, 0),
    "minus": (-1, 0, 0, 0),
    "beta": (4, 0, 3, 0),
    "delta": (0, 0, 0, 5),
}
RANKED = ["alpha", "beta", "gamma", "delta", "minus"]


def graded_notes():
    """The notes of GRADED in stored order."""
    return [make_note(name, vector) for name, vector in GRADED.items()]


def ids(names):
    """Ids of named notes."""
    return [f"id-{name}" for name in names]


def shown_in(prompt, names):
    """The named notes whose content a prompt shows."""
    return {name for name in names if f"{name} content" in prompt}


def view(note):
    """The parts of a note that are not its embedding."""
    return (note.id, note.content, note.time, note.keywords, note.tags, note.context, note.links)


def test_new_note_updates_context_and_attributes_of_a_stored_note():
    # Abstract "trigger updates to the contextual representations"
    memory, store, _ = make_memory(scripted_model(evolution=UPDATE), [make_note("alpha")])
    memory.add("music", "noon")
    for notes in (memory.notes, store.load_snapshot().notes):
        assert len(notes) == 2
        assert view(notes[0]) == (
            "id-alpha",
            "alpha content",
            "alpha time",
            ("evolved-key",),
            ("evolved-tag", "second-tag"),
            "evolved context",
            (),
        )


def test_stored_note_stays_when_the_model_decides_against_it():
    # Abstract "they can trigger updates": an update is possible, not certain
    old = make_note("alpha")
    memory, _, _ = make_memory(scripted_model(evolution={**UPDATE, "should_evolve": False}), [old])
    memory.add("music", "noon")
    assert view(memory.notes[0]) == view(old)


def test_later_notes_meet_the_evolved_note_and_evolve_it_again():
    # §1 Introduction "existing memories to dynamically adapt as new experiences are analyzed"
    def evolve(request):
        stage = len(request.note_ids)
        return {
            **UPDATE,
            "new_context_neighborhood": [f"stage {stage} context"] * 2,
            "new_tags_neighborhood": [[f"stage-{stage}-tag"]] * 2,
        }

    model = scripted_model(evolution=evolve)
    memory, _, _ = make_memory(model, [make_note("alpha")])
    memory.add("music one", "noon")
    first = note_by_id(memory.notes, "id-alpha")
    start = len(model.requests)
    memory.add("music two", "evening")
    second = note_by_id(memory.notes, "id-alpha")
    assert first.context != second.context
    assert first.tags != second.tags
    prompts = {request.step: request.prompt for request in model.requests[start:]}
    for step in ("link", "evolution"):
        assert first.context in prompts[step]
        assert first.tags[0] in prompts[step]
        assert "alpha context" not in prompts[step]


@pytest.mark.parametrize("neighbor_count", [1, 2])
def test_only_similar_notes_can_be_linked(neighbor_count):
    # §1 Introduction "meaningful connections based on semantic similarities"
    # §3.2 Decided: ids that are not among the neighbours shown are dropped
    model = scripted_model(link=[*ids(RANKED), "id-unknown"])
    memory, _, _ = make_memory(model, graded_notes(), neighbor_count=neighbor_count)
    note = memory.add("music", "noon")
    assert sorted(note.links) == sorted(ids(RANKED[:neighbor_count]))


def test_link_call_sees_the_attributes_of_both_notes():
    # §1 Introduction "semantic similarities and shared"
    model = scripted_model()
    memory, _, _ = make_memory(model, [make_note("alpha")])
    memory.add("music", "noon")
    prompt = prompt_of(model, "link")
    wanted = [*ANALYSIS["keywords"], ANALYSIS["context"], "alpha-key", "alpha-word", "alpha-tag", "alpha-label"]
    assert [part for part in wanted if part not in prompt] == []


def test_nearest_notes_are_retrieved_before_the_model_is_asked():
    # §3.3 Memory Evolution "first retrieves the most relevant historical memories"
    model = scripted_model()
    memory, _, _ = make_memory(model, graded_notes(), neighbor_count=2)
    memory.add("music", "noon")
    assert [request.step for request in model.requests] == ["analysis", "link", "evolution"]
    assert shown_in(prompt_of(model, "link"), RANKED) == {"alpha", "beta"}


@pytest.mark.parametrize("chosen", [[], ["beta"], ["alpha", "beta"]], ids=["none", "one", "all"])
def test_the_model_decides_which_neighbors_are_linked(chosen):
    # §3.3 Memory Evolution "whether connections should be established between them"
    # §3.2 "prompt the LLM to analyze potential connections"
    memory, _, _ = make_memory(scripted_model(link=ids(chosen)), graded_notes(), neighbor_count=2)
    note = memory.add("music", "noon")
    assert sorted(note.links) == ids(chosen)


@pytest.mark.parametrize("repeats", [1, 2], ids=["once", "repeated-id"])
def test_links_are_a_set_stored_on_both_notes(repeats):
    # §3.2 "Each generated link li is structured as", Decided: stored on both notes
    model = scripted_model(link=ids(["alpha", "beta"]) * repeats)
    memory, store, _ = make_memory(model, graded_notes())
    note = memory.add("music", "noon")
    assert sorted(note.links) == ids(["alpha", "beta"])
    for notes in (memory.notes, store.load_snapshot().notes):
        links = {stored.id: stored.links for stored in notes}
        assert sorted(links.pop(note.id)) == ids(["alpha", "beta"])
        assert links == {
            "id-alpha": (note.id,),
            "id-beta": (note.id,),
            "id-gamma": (),
            "id-delta": (),
            "id-minus": (),
        }


def test_new_link_joins_the_links_a_note_already_has():
    # §3.2 "Each generated link li is structured as" a set of notes
    notes = [make_note("alpha", links=["beta"]), make_note("beta", (0, 1, 0, 0), links=["alpha"])]
    memory, _, _ = make_memory(scripted_model(link=["id-alpha"]), notes)
    note = memory.add("music", "noon")
    assert sorted(note_by_id(memory.notes, "id-alpha").links) == sorted(["id-beta", note.id])
    assert note_by_id(memory.notes, "id-beta").links == ("id-alpha",)


ENTRIES = st.lists(st.sampled_from(["", "one", "two", "three"]), max_size=6)


@given(count=st.integers(1, 4), contexts=ENTRIES, tags=ENTRIES)
def test_entry_j_updates_the_jth_neighbor_shown(count, contexts, tags):
    # Eq. 7 "evolution process can be formally expressed", Decided: one call, entry j is
    # neighbour j; a missing or empty entry leaves it, surplus entries are ignored
    evolution = {
        "should_evolve": True,
        "actions": ["update_neighbor"],
        "new_context_neighborhood": contexts,
        "new_tags_neighborhood": [[tag] if tag else [] for tag in tags],
    }
    model = scripted_model(evolution=evolution)
    old = [make_note(name, GRADED[name]) for name in RANKED[:count]]
    memory, _, _ = make_memory(model, old)
    added = memory.add("music", "noon")
    prompt = prompt_of(model, "evolution")
    assert [prompt.count(note.content) for note in old] == [1] * count
    order = sorted(old, key=lambda note: prompt.index(note.content))
    for place, before in enumerate(order):
        after = note_by_id(memory.notes, before.id)
        context = contexts[place] if place < len(contexts) else ""
        tag = tags[place] if place < len(tags) else ""
        assert after.context == (context or before.context)
        assert after.tags == ((tag,) if tag else before.tags)
        assert (after.content, after.time, after.keywords) == (before.content, before.time, before.keywords)
    assert len(memory.notes) == count + 1
    assert (added.context, added.tags) == (ANALYSIS["context"], tuple(ANALYSIS["tags"]))


def test_evolution_call_holds_the_new_note_and_its_neighbors():
    # Eq. 7 "evolution process can be formally expressed", Decided: one call per new note
    model = scripted_model()
    memory, _, _ = make_memory(model, graded_notes(), neighbor_count=3)
    memory.add("music tonight", "noon")
    prompt = prompt_of(model, "evolution")
    assert "music tonight" in prompt
    assert ANALYSIS["context"] in prompt
    assert shown_in(prompt, RANKED) == {"alpha", "beta", "gamma"}


def test_query_goes_through_the_encoder_and_ranks_the_notes():
    # Figure 2 "Memory Retrieval" of the figure: "Text Query Model Query Embedding"
    model = scripted_model()
    memory, _, encoder = make_memory(model, graded_notes())
    found = memory.retrieve("some music", k=5)
    assert "some music" in encoder.seen
    assert [hit.note.id for hit in found] == ids(RANKED)
    assert [hit.similarity for hit in found] == pytest.approx([1.0, 0.8, 0.6, 0.0, -1.0], abs=1e-6)
    assert [hit.is_linked for hit in found] == [False] * 5
    assert model.requests == []


def test_note_carries_context_keywords_tags_and_embedding():
    # Figure 2 "Context Keywords Tags Embedding" are the parts of a note in the figure
    from amem.notes.note import embedding_text

    analysis = {"keywords": ["photo", "lens", "light"], "context": "About food.", "tags": ["sport", "a", "b"]}
    memory, _, _ = make_memory(scripted_model(analysis=analysis))
    note = memory.add("music", "noon")
    assert (note.context, note.keywords, note.tags) == ("About food.", ("photo", "lens", "light"), ("sport", "a", "b"))
    expected = AxisEncoder().encode([embedding_text(note.content, note.keywords, note.tags, note.context)])[0]
    assert note.embedding.tolist() == pytest.approx(expected.tolist())
    assert note.embedding.tolist() == pytest.approx([1, 1, 1, 1])


@pytest.mark.parametrize(
    ("links", "k", "expected"),
    [
        ({}, 2, ["alpha", "beta"]),
        ({"alpha": ["minus"]}, 1, ["alpha", "minus"]),
        ({"alpha": ["beta"]}, 2, ["alpha", "beta"]),
        ({"alpha": ["delta"], "delta": ["minus"]}, 1, ["alpha", "delta"]),
        ({"alpha": ["minus"], "beta": ["delta"]}, 2, ["alpha", "beta", "minus", "delta"]),
        ({"alpha": ["minus"], "beta": ["minus"]}, 2, ["alpha", "beta", "minus"]),
        ({"gamma": ["minus"]}, 2, ["alpha", "beta"]),
    ],
    ids=["no-link", "one-link", "link-in-top-k", "one-hop", "order", "shared-once", "not-retrieved"],
)
def test_linked_notes_follow_the_most_similar_ones(links, k, expected):
    # §3.3 Memory Evolution "similar memories that are linked", Decided: top k, then one hop, each once
    both = {name: list(links.get(name, [])) for name in GRADED}
    for name, others in links.items():
        for other in others:
            both[other].append(name)
    notes = [make_note(name, vector, both[name]) for name, vector in GRADED.items()]
    memory, _, _ = make_memory(scripted_model(), notes)
    found = memory.retrieve("music", k=k)
    assert [hit.note.id for hit in found] == ids(expected)
    assert [hit.is_linked for hit in found[k:]] == [True] * (len(expected) - k)


def test_link_made_by_add_brings_the_other_note():
    # §3.3 Memory Evolution "similar memories that are linked", our decision
    memory, _, _ = make_memory(scripted_model(link=["id-alpha"]), [make_note("alpha", (0, 1, 0, 0))])
    note = memory.add("music", "noon")
    assert [hit.note.id for hit in memory.retrieve("music", k=1)] == [note.id, "id-alpha"]
    assert [hit.note.id for hit in memory.retrieve("photo", k=1)] == ["id-alpha", note.id]


def test_every_question_gets_its_own_relevant_notes():
    # §3.4 Retrieve Relative Memory "performs context-aware memory retrieval to provide the agent"
    notes = [make_note("song", (1, 0, 0, 0)), make_note("lens", (0, 1, 0, 0)), make_note("soup", (0, 0, 1, 0))]
    model = scripted_model(answer="yes")
    memory, _, _ = make_memory(model, notes)
    for question, name in (("Which music?", "song"), ("Which photo?", "lens"), ("Which food?", "soup")):
        answer = memory.answer(question, k=1)
        request = model.requests[-1]
        assert request.step == "answer"
        assert question in request.prompt
        assert shown_in(request.prompt, ["song", "lens", "soup"]) == {name}
        assert [hit.note.id for hit in answer.retrieved] == [f"id-{name}"]
        assert answer.text == "yes"
    assert len(model.requests) == 3


def test_linked_notes_reach_the_answer_prompt():
    # §3.4 Retrieve Relative Memory "provide the agent with relevant historical information": all that retrieval returns
    notes = [make_note("song", links=["soup"]), make_note("soup", (0, 0, 1, 0), links=["song"])]
    model = scripted_model()
    memory, _, _ = make_memory(model, notes)
    answer = memory.answer("Which music?", k=1)
    assert [hit.note.id for hit in answer.retrieved] == ["id-song", "id-soup"]
    assert shown_in(model.requests[-1].prompt, ["song", "soup"]) == {"song", "soup"}


def test_empty_memory_has_nothing_to_retrieve():
    # §3.4 Retrieve Relative Memory "performs context-aware memory retrieval" with nothing stored yet
    memory, _, _ = make_memory(scripted_model())
    assert memory.retrieve("music", k=3) == ()


@pytest.mark.parametrize("k", [1, 3, 5, 9], ids=["one", "some", "all", "more-than-stored"])
def test_retrieval_selects_the_top_k(k):
    # Appendix A.3 Comparison Results "our selective top-k retrieval mechanism"
    memory, _, _ = make_memory(scripted_model(), graded_notes())
    assert [hit.note.id for hit in memory.retrieve("music", k=k)] == ids(RANKED[:k])


def test_negative_k_is_refused():
    # Appendix A.3 Comparison Results "selective top-k retrieval mechanism" needs a count
    memory, _, _ = make_memory(scripted_model(), graded_notes())
    with pytest.raises(ValueError, match="k"):
        memory.retrieve("music", k=-1)


@pytest.mark.parametrize("neighbor_count", [1, 3, 5, 9], ids=["one", "some", "all", "more-than-stored"])
def test_evolution_changes_only_the_selected_notes(neighbor_count):
    # Appendix A.3 Comparison Results "facilitates dynamic memory evolution" from the top-k notes only
    evolution = {**UPDATE, "new_context_neighborhood": ["evolved context"] * 9}
    model = scripted_model(evolution=evolution)
    memory, _, _ = make_memory(model, graded_notes(), neighbor_count=neighbor_count)
    memory.add("music", "noon")
    assert shown_in(prompt_of(model, "evolution"), RANKED) == set(RANKED[:neighbor_count])
    changed = {note.id for note in memory.notes if note.context == "evolved context"}
    assert changed == set(ids(RANKED[:neighbor_count]))
