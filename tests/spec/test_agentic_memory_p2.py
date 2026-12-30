"""Spec of note construction, linking, evolution and retrieval of the memory object."""

import pytest
from helpers_agentic_memory_p2 import (
    ANALYSIS,
    RANKED,
    Script,
    by_content,
    described,
    evolution,
    fill,
    flat,
    make_memory,
    shown_order,
)

OLD, NEW = "old alpha", "new alpha beta"


@pytest.fixture
def script():
    return Script()


def test_one_add_links_and_updates_the_existing_note(script):
    """§1 Introduction "not only creates new links but also enables dynamic evolution"."""
    memory = make_memory(script)
    old = memory.add(OLD, "day 1")
    script.link = {"suggested_connections": [old.id]}
    script.evolution = evolution(
        should_evolve=True, actions=["update_neighbor"], new_context_neighborhood=["Seen anew."]
    )
    new = memory.add(NEW, "day 2")
    stored = by_content(memory)
    assert list(stored) == [OLD, NEW]
    assert new.links == stored[NEW].links == (old.id,)
    assert stored[OLD].links == (new.id,)
    assert stored[OLD].context == "Seen anew."
    assert (stored[OLD].id, stored[OLD].time) == (old.id, "day 1")
    assert stored[NEW].context == ANALYSIS["context"]


def test_first_note_has_nothing_to_link_or_update(script):
    """§1 Introduction "contextual representations of existing memories": there is none yet."""
    memory = make_memory(script)
    note = memory.add(OLD, "day 1")
    assert note.links == ()
    assert [described(n) for n in memory.notes] == [described(note)]


def test_links_are_kept_when_the_model_does_not_evolve(script):
    """§1 Introduction "they can trigger updates": an update is possible, not forced."""
    memory = make_memory(script)
    old = memory.add(OLD, "day 1")
    script.link = {"suggested_connections": [old.id]}
    script.evolution = evolution(
        should_evolve=False, actions=["update_neighbor"], new_context_neighborhood=["Seen anew."]
    )
    new = memory.add(NEW, "day 2")
    assert new.links == (old.id,)
    assert described(by_content(memory)[OLD]) == described(old)


def test_later_notes_refine_what_earlier_ones_changed(script):
    """§1 Introduction "continuously refine and deepen": each step starts from the evolved note."""
    memory = make_memory(script)
    memory.add(OLD, "day 1")
    for day, description in ((2, "Second reading."), (3, "Third reading.")):
        script.evolution = evolution(
            should_evolve=True,
            actions=["update_neighbor"],
            new_context_neighborhood=[description] * (day - 1),
        )
        memory.add(f"later {day} beta", f"day {day}")
        assert by_content(memory)[OLD].context == description
    assert "Second reading." in script.last("evolution").prompt
    assert len(memory.notes) == 3


def test_a_link_is_stored_on_both_notes_and_brings_the_other(script):
    """§3.3 Memory Evolution Decided: a link joins two notes, retrieval of either brings the other."""
    memory = make_memory(script)
    left = memory.add("left alpha", "day 1")
    script.link = {"suggested_connections": [left.id]}
    right = memory.add("right beta", "day 2")
    assert [note.links for note in memory.notes] == [(right.id,), (left.id,)]
    for query, expected in (("alpha", [left.id, right.id]), ("beta", [right.id, left.id])):
        hits = memory.retrieve(query, k=1)
        assert [hit.note.id for hit in hits] == expected
        assert [hit.is_linked for hit in hits] == [False, True]


def test_ids_that_were_not_shown_are_dropped(script):
    """§3.3 Memory Evolution Decided: ids that are not among the neighbours shown are dropped."""
    memory = make_memory(script, neighbor_count=1)
    near = memory.add("near alpha", "day 1")
    far = memory.add("far beta", "day 2")
    script.link = {"suggested_connections": ["no-such-id", far.id, near.id, near.id]}
    new = memory.add("new alpha", "day 3")
    assert new.links == (near.id,)
    assert [note.links for note in memory.notes] == [(new.id,), (), (near.id,)]


def test_a_group_of_notes_becomes_interconnected(script):
    """§3.3 Memory Evolution "become interconnected through their similar contextual descriptions"."""
    memory = make_memory(script)
    for content in ("one alpha", "two alpha", "three alpha"):
        script.link = {"suggested_connections": [note.id for note in memory.notes]}
        memory.add(content, "day 1")
    ids = {note.id for note in memory.notes}
    for note in memory.notes:
        assert set(note.links) == ids - {note.id}
        assert len(note.links) == 2


def test_the_model_writes_keywords_tags_and_context(script):
    """§3.1 "generate these semantic components" from the interaction."""
    memory = make_memory(script)
    content = "Good news, Emil: I love photography!"
    note = memory.add(content, "8:20 am on 14 November, 2023")
    assert script.requests[0].step == "analysis"
    assert content in script.requests[0].prompt
    assert "8:20 am on 14 November, 2023" in script.requests[0].prompt
    for found in (note, memory.notes[0]):
        assert found.content == content
        assert found.time == "8:20 am on 14 November, 2023"
        assert found.keywords == tuple(ANALYSIS["keywords"])
        assert found.tags == tuple(ANALYSIS["tags"])
        assert found.context == ANALYSIS["context"]


@pytest.mark.parametrize("reply", ["", "photography", '{"keywords": ["a", "b"'])
def test_an_unusable_analysis_stores_nothing(script, reply):
    """§3.1 "leverage an LLM to analyze": empty, not JSON, or cut off is an error."""
    from amem.notes.errors import ModelReplyError

    memory = make_memory(script)
    script.analysis = reply
    with pytest.raises(ModelReplyError):
        memory.add(OLD, "day 1")
    assert memory.notes == ()


@pytest.mark.parametrize(
    "contents",
    [
        ["Two sentences. Still one unit."],
        ["first line\nsecond line\n\nnew paragraph"],
        ["same alpha", "same alpha"],
        ["one alpha", "two beta", "three gamma"],
    ],
)
def test_one_interaction_makes_one_note(script, contents):
    """§3.1 "each note captures a single, self-contained unit"."""
    memory = make_memory(script)
    added = [memory.add(content, "day 1") for content in contents]
    assert [note.content for note in memory.notes] == contents
    assert [note.id for note in memory.notes] == [note.id for note in added]
    assert len({note.id for note in added}) == len(contents)
    assert script.steps().count("analysis") == len(contents)


def test_evolution_comes_after_the_links(script):
    """§3.3 "After creating links for the new memory"."""
    memory = make_memory(script)
    memory.add(OLD, "day 1")
    script.requests.clear()
    memory.add(NEW, "day 2")
    assert script.steps() == ["analysis", "link", "evolution"]


def test_only_the_retrieved_notes_evolve(script):
    """§3.3 "evolves the retrieved memories": a note outside the neighbours stays."""
    memory = make_memory(script, neighbor_count=2)
    before = fill(memory, ["far gamma", "near alpha", "close alpha alpha beta"])
    script.evolution = evolution(
        should_evolve=True,
        actions=["update_neighbor"],
        new_context_neighborhood=["Evolved."] * 3,
    )
    memory.add("new alpha", "day 4")
    after = by_content(memory)
    assert "far gamma" not in script.last("evolution").prompt
    assert described(after["far gamma"]) == described(before["far gamma"])
    assert after["near alpha"].context == after["close alpha alpha beta"].context == "Evolved."
    assert after["new alpha"].context == ANALYSIS["context"]


def test_the_prompt_holds_the_text_of_both_sides(script):
    """§3.3 "textual information and relationships with the new memory"."""
    memory = make_memory(script)
    memory.add(OLD, "day 1")
    script.analysis = {
        "keywords": ["fresh-a", "fresh-b", "fresh-c"],
        "context": "A fresh description.",
        "tags": ["t1", "t2", "t3"],
    }
    memory.add(NEW, "day 2")
    prompt = script.last("evolution").prompt
    for text in (NEW, "A fresh description.", *script.analysis["keywords"]):
        assert text in prompt
    for text in (OLD, ANALYSIS["context"], *ANALYSIS["keywords"]):
        assert text in prompt
    assert prompt.index(NEW) < prompt.index(OLD)


@pytest.mark.parametrize(
    ("variant", "steps"),
    [
        ("without_evolution", ["analysis", "link"]),
        ("without_links_and_evolution", ["analysis"]),
    ],
)
def test_a_variant_leaves_its_steps_out(script, variant, steps):
    """§3.3 "evolves the retrieved memories" is the step a variant switches off."""
    memory = make_memory(script, variant=variant)
    old = memory.add(OLD, "day 1")
    script.requests.clear()
    script.evolution = evolution(should_evolve=True, actions=["update_neighbor"], new_context_neighborhood=["Evolved."])
    memory.add(NEW, "day 2")
    assert script.steps() == steps
    assert described(by_content(memory)[OLD]) == described(old)


@pytest.mark.parametrize("k", [1, 3, 5, 9])
def test_the_answer_prompt_holds_exactly_the_k_most_relevant(script, k):
    """§3.4 Retrieve Relative Memory "retrieve the k most relevant memories"; k at, below and above the store size."""
    memory = make_memory(script)
    fill(memory, [RANKED[i] for i in (3, 0, 4, 2, 1)])
    question = "Which alpha was it?"
    answer = memory.answer(question, k=k)
    prompt = script.last("answer").prompt
    assert [hit.note.content for hit in answer.retrieved] == list(RANKED[:k])
    assert [content for content in RANKED if content in prompt] == list(RANKED[:k])
    assert shown_order(prompt, RANKED[:k]) == list(RANKED[:k])
    assert prompt.rindex(question) > max(prompt.index(content) for content in RANKED[:k])
    assert answer.text == "photography"


def test_the_prompt_uses_the_printed_layout(script):
    """§3.4 Retrieve Relative Memory Decided: every note in the layout of Appendix B.4, the reply is JSON."""
    memory = make_memory(script)
    memory.add("m1 alpha", "8:20 am on 14 November, 2023")
    memory.answer("Which alpha?", k=1)
    request = script.last("answer")
    values = {
        "talk start time:": "8:20 am on 14 November, 2023",
        "memory content:": "m1 alpha",
        "memory context:": ANALYSIS["context"],
        "memory keywords:": "kw-first",
        "memory tags:": "tag-one",
    }
    places = [request.prompt.index(label) for label in values]
    assert places == sorted(places)
    for place, (label, value) in zip(places, values.items(), strict=True):
        assert request.prompt[place + len(label) :].lstrip(" ['\"").startswith(value)
    for word in ANALYSIS["keywords"] + ANALYSIS["tags"]:
        assert word in request.prompt
    assert set(request.response_schema["properties"]) == {"answer"}


def test_linked_notes_follow_the_k_most_similar(script):
    """§3.4 Retrieve Relative Memory Decided: one hop, each note once, in the order of the notes that bring them."""
    memory = make_memory(script)
    first = memory.add("first alpha", "day 1")
    second = memory.add("second alpha alpha beta", "day 2")
    script.link = {"suggested_connections": [second.id]}
    by_second = memory.add("bysecond beta", "day 3")
    script.link = {"suggested_connections": [first.id, second.id]}
    by_both = memory.add("byboth gamma", "day 4")
    script.link = {"suggested_connections": [by_both.id]}
    two_hops = memory.add("twohops gamma", "day 5")
    hits = memory.answer("alpha", k=2).retrieved
    expected = [first.id, second.id, by_both.id, by_second.id]
    assert [hit.note.id for hit in hits] == expected
    assert [hit.is_linked for hit in hits] == [False, False, True, True]
    prompt = script.last("answer").prompt
    assert by_both.content in prompt
    assert two_hops.content not in prompt


@pytest.mark.parametrize("reply", ["", '{"answer": ""}', '{"reply": "x"}', '["x"]', '{"answer":'])
def test_an_answer_in_another_form_is_an_error(script, reply):
    """§3.4 Retrieve Relative Memory Decided: the reply is JSON with the one field answer."""
    from amem.notes.errors import ModelReplyError

    memory = make_memory(script)
    memory.add(OLD, "day 1")
    script.answer = reply
    with pytest.raises(ModelReplyError):
        memory.answer("alpha", k=1)


@pytest.mark.parametrize("k", [1, 2, 4, 5, 6])
def test_k_sets_the_number_of_retrieved_notes(script, k):
    """§4.5 Hyperparameter Analysis "controls the number of relevant memories retrieved"."""
    memory = make_memory(script)
    fill(memory, reversed(RANKED))
    hits = memory.retrieve("alpha", k=k)
    assert [hit.note.content for hit in hits] == list(RANKED[:k])
    assert not any(hit.is_linked for hit in hits)
    similarities = [1, 2 / 5**0.5, 0.5**0.5, 1 / 5**0.5, 0][:k]
    assert [hit.similarity for hit in hits] == pytest.approx(similarities, abs=1e-2)


def test_each_interaction_has_its_own_k(script):
    """§4.5 Hyperparameter Analysis "number of relevant memories retrieved for each interaction": each call has its own."""
    memory = make_memory(script, neighbor_count=1)
    fill(memory, RANKED)
    assert [len(memory.retrieve("alpha", k=k)) for k in (3, 1, 4)] == [3, 1, 4]
    assert [len(memory.answer("alpha", k=k).retrieved) for k in (2, 5)] == [2, 5]


def test_without_k_ten_notes_are_retrieved(script):
    """§4.5 Hyperparameter Analysis "memory retrieval parameter k": 10 is the general value of the paper."""
    memory = make_memory(script, neighbor_count=1)
    fill(memory, [f"note {n} alpha" for n in range(12)])
    assert len(memory.retrieve("alpha")) == 10
    assert len(memory.answer("alpha").retrieved) == 10


def test_an_empty_memory_gives_nothing(script):
    """§4.5 Hyperparameter Analysis "number of relevant memories retrieved" is 0 when nothing is stored."""
    assert make_memory(script).retrieve("alpha", k=3) == ()


def test_a_negative_k_is_refused(script):
    """§4.5 Hyperparameter Analysis "the number of relevant memories" cannot be negative."""
    memory = make_memory(script)
    memory.add(OLD, "day 1")
    with pytest.raises((ValueError, TypeError)):
        memory.retrieve("alpha", k=-1)


def test_the_prompt_asks_for_the_printed_form(script):
    """Appendix B.1 "Format the response as a JSON object"."""
    memory = make_memory(script)
    memory.add(OLD, "day 1")
    request = script.requests[0]
    prompt = flat(request.prompt)
    for line in (
        "Format the response as a JSON object:",
        '"keywords": [ // several specific, distinct keywords that capture key concepts and',
        "Order from most to least important",
        "Don't include keywords that are the name of the speaker or time",
        "At least three keywords, but don't be too redundant. ],",
        '"context": // one sentence summarizing:',
        "Intended audience/purpose ,",
        '"tags": [ // several broad categories/themes for classification',
        "Include domain, format, and type tags",
        "At least three tags, but don't be too redundant. ]",
    ):
        assert line in prompt
    assert set(request.response_schema["properties"]) == {"keywords", "context", "tags"}


def test_the_order_of_the_lists_is_kept(script):
    """Appendix B.1 "Order from most to least important"."""
    script.analysis = {
        "keywords": ["zebra", "apple", "mango", "berry"],
        "context": "One sentence.",
        "tags": ["work", "chat", "advice"],
    }
    note = make_memory(script).add(OLD, "day 1")
    assert note.keywords == ("zebra", "apple", "mango", "berry")
    assert note.tags == ("work", "chat", "advice")
    assert note.context == "One sentence."


@pytest.mark.parametrize(
    "change",
    [
        {"keywords": None},
        {"context": None},
        {"tags": None},
        {"keywords": "one, two, three"},
        {"tags": {"a": 1}},
        {"context": ["One sentence."]},
    ],
)
def test_a_reply_in_another_form_is_an_error(script, change):
    """Appendix B.1 "Format the response as a JSON object": None here means the field is missing."""
    from amem.notes.errors import ModelReplyError

    reply = ANALYSIS | change
    script.analysis = {name: value for name, value in reply.items() if value is not None}
    memory = make_memory(script)
    with pytest.raises(ModelReplyError):
        memory.add(OLD, "day 1")
    assert memory.notes == ()


@pytest.mark.parametrize(
    ("should_evolve", "actions", "strengthens", "updates"),
    [
        (True, ["strengthen"], True, False),
        (True, ["update_neighbor"], False, True),
        (True, ["strengthen", "update_neighbor"], True, True),
        (True, ["update_neighbor", "strengthen"], True, True),
        (True, ["merge"], False, False),
        (True, ["prune"], False, False),
        (True, ["strengthen", "merge", "prune"], True, False),
        (True, [], False, False),
        (False, ["strengthen", "update_neighbor"], False, False),
    ],
)
def test_each_action_changes_only_its_part(script, should_evolve, actions, strengthens, updates):
    """Appendix B.3 Decided: what each action does.

    Appendix B.3 Decided: the object is applied; its "actions" list may hold several at once.
    """
    memory = make_memory(script)
    old = memory.add(OLD, "day 1")
    script.evolution = evolution(
        should_evolve=should_evolve,
        actions=actions,
        suggested_connections=[old.id],
        tags_to_update=["sharper"],
        new_context_neighborhood=["Evolved."],
        new_tags_neighborhood=[["evolved-tag"]],
        new_keywords_neighborhood=[["evolved-kw"]],
    )
    new = memory.add(NEW, "day 2")
    stored = by_content(memory)
    assert list(stored) == [OLD, NEW]
    assert new.links == stored[NEW].links == ((old.id,) if strengthens else ())
    assert stored[OLD].links == ((new.id,) if strengthens else ())
    assert new.tags == stored[NEW].tags == (("sharper",) if strengthens else old.tags)
    evolved = (("evolved-kw",), ("evolved-tag",), "Evolved.")
    assert described(stored[OLD]) == (evolved if updates else described(old))
    assert (stored[NEW].keywords, stored[NEW].context) == (old.keywords, old.context)


def test_strengthen_adds_to_the_links_and_keeps_tags_without_new_ones(script):
    """Appendix B.3 Decided: links are added, tags replaced only when the list is not empty."""
    memory = make_memory(script)
    one, two = fill(memory, ["one alpha", "two beta"]).values()
    script.link = {"suggested_connections": [one.id]}
    script.evolution = evolution(should_evolve=True, actions=["strengthen"], suggested_connections=[two.id, one.id])
    new = memory.add("new alpha beta", "day 3")
    assert sorted(new.links) == sorted([one.id, two.id])
    assert new.tags == tuple(ANALYSIS["tags"])


def test_the_prompt_asks_the_printed_question(script):
    """Appendix B.3 "What specific actions should be taken"."""
    memory = make_memory(script)
    fill(memory, [OLD, NEW])
    prompt = flat(script.last("evolution").prompt)
    assert "What specific actions should be taken (strengthen, update_neighbor)?" in prompt


def test_the_list_sentence_stays_but_the_reply_is_an_object(script):
    """Appendix B.3 Decided: the JSON object; the list sentence stays in the prompt."""
    from amem.notes.errors import ModelReplyError

    memory = make_memory(script)
    fill(memory, [OLD, NEW])
    request = script.last("evolution")
    prompt = flat(request.prompt)
    sentence = "returned in a list format according to the sequence: [[new_memory],"
    assert sentence in prompt
    assert "[neighbor_memory_1], ...[neighbor_memory_n]]" in prompt
    assert "These actions can be combined." in prompt
    assert prompt.index(sentence) < prompt.index("Return your decision in JSON format")
    assert request.response_schema["type"] == "object"
    script.evolution = '[["new memory"], ["neighbor memory"]]'
    with pytest.raises(ModelReplyError):
        memory.add("third alpha", "day 3")


def test_the_prompt_and_the_schema_name_every_field(script):
    """Appendix B.3 Decided: the six printed fields and the added one for keywords."""
    memory = make_memory(script)
    fill(memory, [OLD, NEW])
    request = script.last("evolution")
    prompt = flat(request.prompt)
    assert "Return your decision in JSON format with the following structure:" in prompt
    for line in (
        '"should_evolve": true/false,',
        '"actions": ["strengthen", "merge", "prune"],',
        '"suggested_connections": ["neighbor_memory_ids"],',
        '"tags_to_update": ["tag_1",..."tag_n"],',
        '"new_context_neighborhood": ["new context",...,"new context"],',
        '"new_tags_neighborhood": [["tag_1",...,"tag_n"],...["tag_1",...,"tag_n"]],',
        "new_keywords_neighborhood",
    ):
        assert line in prompt
    assert set(request.response_schema["properties"]) == set(evolution())


def test_entry_j_updates_the_neighbour_shown_as_j(script):
    """Appendix B.3 "JSON format with the following structure": entry j is for neighbour j as shown."""
    contents = ["far gamma", "near alpha", "middle alpha beta"]
    memory = make_memory(script)
    fill(memory, contents)

    def reply(request):
        order = shown_order(request.prompt, contents)
        return evolution(
            should_evolve=True,
            actions=["update_neighbor"],
            new_context_neighborhood=[f"About {content}." for content in order],
            new_tags_neighborhood=[[f"tag {content}", "shared"] for content in order],
            new_keywords_neighborhood=[[f"kw {content}", "common"] for content in order],
        )

    script.evolution = reply
    memory.add("new alpha", "day 4")
    stored = by_content(memory)
    for content in contents:
        assert described(stored[content]) == (
            (f"kw {content}", "common"),
            (f"tag {content}", "shared"),
            f"About {content}.",
        )


FULL_ENTRY = {
    "new_context_neighborhood": ["Evolved."],
    "new_tags_neighborhood": [["evolved-tag"]],
    "new_keywords_neighborhood": [["evolved-kw"]],
}


@pytest.mark.parametrize(
    "fields",
    [
        {},
        FULL_ENTRY,
        {
            "new_context_neighborhood": ["Evolved.", ""],
            "new_tags_neighborhood": [["evolved-tag"], []],
            "new_keywords_neighborhood": [["evolved-kw"], []],
        },
        {
            "new_context_neighborhood": ["Evolved.", "", "Surplus."],
            "new_tags_neighborhood": [["evolved-tag"], [], ["surplus"]],
            "new_keywords_neighborhood": [["evolved-kw"], [], ["surplus"]],
        },
        *({name: value} for name, value in FULL_ENTRY.items()),
    ],
    ids=["none", "short", "empty", "surplus", "context_only", "tags_only", "keywords_only"],
)
def test_missing_empty_and_surplus_entries_change_nothing(script, fields):
    """Appendix B.3 "JSON format with the following structure": each list is applied on its own."""
    contents = ["one alpha", "two alpha beta"]
    memory = make_memory(script)
    before = fill(memory, contents)
    script.evolution = evolution(should_evolve=True, actions=["update_neighbor"], **fields)
    memory.add("new alpha", "day 3")
    first, second = shown_order(script.last("evolution").prompt, contents)
    after = by_content(memory)
    old = before[first]
    assert described(after[first]) == (
        ("evolved-kw",) if "new_keywords_neighborhood" in fields else old.keywords,
        ("evolved-tag",) if "new_tags_neighborhood" in fields else old.tags,
        "Evolved." if "new_context_neighborhood" in fields else old.context,
    )
    assert described(after[second]) == described(before[second])
    assert len(after) == 3


def test_keywords_stay_when_the_added_field_is_absent(script):
    """Appendix B.3 Decided: a reply with only the six printed fields is accepted."""
    memory = make_memory(script)
    old = memory.add(OLD, "day 1")
    reply = evolution(should_evolve=True, actions=["update_neighbor"], new_context_neighborhood=["Evolved."])
    del reply["new_keywords_neighborhood"]
    script.evolution = reply
    memory.add(NEW, "day 2")
    stored = by_content(memory)[OLD]
    assert (stored.keywords, stored.context) == (old.keywords, "Evolved.")


@pytest.mark.parametrize(
    "change",
    [
        {"should_evolve": None},
        {"should_evolve": "perhaps"},
        {"actions": 3},
        {"suggested_connections": {"id": 1}},
        {"tags_to_update": 1.5},
        {"new_context_neighborhood": "Evolved."},
        {"new_tags_neighborhood": ["flat"]},
        {"new_keywords_neighborhood": ["flat"]},
    ],
)
def test_a_field_in_another_form_is_an_error(script, change):
    """Appendix B.3 "JSON format with the following structure"; None means the field is missing."""
    from amem.notes.errors import ModelReplyError

    memory = make_memory(script)
    memory.add(OLD, "day 1")
    reply = evolution() | change
    script.evolution = {name: value for name, value in reply.items() if value is not None}
    with pytest.raises(ModelReplyError):
        memory.add(NEW, "day 2")
