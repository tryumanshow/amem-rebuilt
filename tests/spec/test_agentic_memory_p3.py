"""Notes, links and evolution seen from the public interface of the memory."""

import numpy as np
import pytest
from helpers_agentic_memory_p3 import (
    VOCABULARY,
    Conversation,
    Memo,
    attributes,
    evolution,
    expected_embedding,
    make_store,
)

STORES = pytest.mark.parametrize("store_kind", ["process", "sqlite"])


def positions(notes, ids):
    """Positions of the notes with these ids, sorted."""
    order = [note.id for note in notes]
    return sorted(order.index(note_id) for note_id in ids)


@pytest.mark.parametrize(
    "links",
    [
        pytest.param({}, id="no_link"),
        pytest.param({1: [0], 2: [1], 3: [2]}, id="chain"),
        pytest.param({1: [0], 2: [0], 3: [0]}, id="star"),
        pytest.param({1: [0], 3: [2]}, id="two_networks"),
        pytest.param({1: [0], 2: [0, 1], 3: [0, 1, 2]}, id="complete"),
    ],
)
def test_links_form_the_network(links):
    """Abstract "interconnected knowledge networks through dynamic indexing and linking"."""
    talk = Conversation([Memo(f"entry {word}") for word in VOCABULARY[:4]], links=links)
    notes = talk.add_all()
    expected = {position: set() for position in range(4)}
    for new, olds in links.items():
        for old in olds:
            expected[new].add(old)
            expected[old].add(new)
    actual = {place: positions(notes, note.links) for place, note in enumerate(notes)}
    assert actual == {place: sorted(others) for place, others in expected.items()}


def test_index_follows_every_new_note():
    """Abstract "dynamic indexing and linking": a note is found as soon as it is added."""
    talk = Conversation([Memo(f"entry {word}") for word in VOCABULARY])
    for position, word in enumerate(VOCABULARY):
        note = talk.add(position)
        found = talk.memory.retrieve(word, k=1)
        assert [hit.note.id for hit in found] == [note.id]
        assert found[0].similarity == pytest.approx(1.0)


def test_new_memory_gets_the_generated_attributes():
    """Abstract "contextual descriptions, keywords, and tags" come from the model, per memory."""
    memos = [
        Memo("took photos by the river", "Nora talks of a hobby", ("photo", "river"), ("hobby",)),
        Memo("wrote music at home", "Emil talks of work", ("song", "studio", "music"), ("art", "x")),
    ]
    talk = Conversation(memos)
    returned = [talk.add(position) for position in range(2)]
    for memo, note, stored in zip(memos, returned, talk.memory.notes, strict=True):
        assert attributes(note) == attributes(stored)
        assert (note.context, note.keywords, note.tags) == (memo.context, memo.keywords, memo.tags)
    prompts = talk.prompts("analysis")
    assert len(prompts) == 2
    assert [memo.content in prompt for memo, prompt in zip(memos, prompts, strict=True)] == [True] * 2


@pytest.mark.parametrize(
    "reply_text",
    [
        pytest.param("", id="empty"),
        pytest.param('{"keywords": ["a"], "context": "b", "ta', id="cut_off"),
        pytest.param('{"context": "b", "tags": ["c"]}', id="no_keywords"),
        pytest.param('{"keywords": ["a"], "tags": ["c"]}', id="no_context"),
        pytest.param('{"keywords": ["a"], "context": "b"}', id="no_tags"),
    ],
)
def test_incomplete_analysis_makes_no_note(reply_text):
    """Abstract "contextual descriptions, keywords, and tags": a reply without one is refused."""
    from amem.language.scripted import ScriptedModel, WordHashEncoder
    from amem.memory.agentic_memory import AgenticMemory
    from amem.notes.errors import ModelReplyError
    from amem.stores.note_store import InMemoryNoteStore

    store = InMemoryNoteStore()
    memory = AgenticMemory(ScriptedModel(lambda request: reply_text), WordHashEncoder(), store=store)
    with pytest.raises(ModelReplyError):
        memory.add("took photos", "today")
    assert memory.notes == ()
    assert store.load_snapshot().notes == ()


@pytest.mark.parametrize("chosen", [[], [1], [0, 2], [2, 1, 0]])
def test_links_are_the_connections_found_in_history(chosen):
    """Abstract "analyzes historical memories to identify relevant connections"."""
    talk = Conversation([Memo(f"entry {n} river") for n in range(4)], links={3: chosen})
    notes = talk.add_all()
    prompt = talk.prompts("link")[-1]
    assert all(f"entry {n} river" in prompt for n in range(4))
    assert positions(notes, notes[3].links) == sorted(chosen)


def test_first_memory_has_no_history_to_link():
    """Abstract "analyzes historical memories to identify": without any, an invented id is no link."""
    talk = Conversation([Memo("entry river")], links={0: ["invented"]})
    (note,) = talk.add_all()
    assert note.links == ()


def test_one_add_triggers_link_and_evolution():
    """§1 Introduction "new memories automatically trigger two key operations"."""
    update = evolution(actions=["update_neighbor"], new_context_neighborhood=["evolved river"])
    talk = Conversation(
        [Memo("first river"), Memo("second river"), Memo("third river")],
        links={1: [0]},
        evolutions={1: update},
    )
    talk.add(0)
    for position in (1, 2):
        before = len(talk.model.requests)
        talk.add(position)
        steps = [request.step for request in talk.model.requests[before:]]
        assert steps == ["analysis", "link", "evolution"]
        prompt = talk.model.requests[-1].prompt
        assert talk.memos[position].content in prompt
        assert "first river" in prompt
    old, new, _ = talk.memory.notes
    assert new.links == (old.id,)
    assert old.context == "evolved river"


def test_first_memory_is_kept_without_neighbors():
    """§1 Introduction "new memories automatically trigger": nothing to link or to evolve yet."""
    update = evolution(
        actions=["update_neighbor"],
        new_context_neighborhood=["surplus"],
        new_tags_neighborhood=[["surplus"]],
        new_keywords_neighborhood=[["surplus"]],
    )
    memo = Memo("first river")
    (note,) = Conversation([memo], evolutions={0: update}).add_all()
    assert (note.context, note.tags, note.keywords) == (memo.context, memo.tags, memo.keywords)
    assert note.links == ()


@pytest.mark.parametrize("attribute", ["context", "keywords", "tags"])
def test_shared_attribute_makes_the_candidate(attribute):
    """§1 Introduction "identifying shared attributes and similar contextual descriptions".

    Only one attribute has a known word, and the memory that shares it is stored second.
    """

    def memo(content, word):
        return Memo(content, **{attribute: word if attribute == "context" else (word,)})

    talk = Conversation(
        [memo("alpha entry", "garden"), memo("beta entry", "piano"), memo("gamma entry", "piano")],
        links={2: [0, 1]},
        neighbor_count=1,
    )
    notes = talk.add_all()
    assert notes[2].links == (notes[1].id,)
    assert notes[0].links == ()


def test_link_call_reads_the_attributes_of_both_sides():
    """§1 Introduction "shared attributes and similar contextual descriptions" are in the link prompt."""
    old = Memo("alpha river", "context of alpha", ("keyalpha", "keyone"), ("tagalpha",))
    new = Memo("beta river", "context of beta", ("keybeta", "keytwo"), ("tagbeta",))
    talk = Conversation([old, new])
    notes = talk.add_all()
    prompt = talk.prompts("link")[-1]
    for memo in (old, new):
        assert all(text in prompt for text in (memo.content, memo.context, *memo.keywords))
    assert notes[0].id in prompt


@STORES
def test_interactions_are_stored_as_notes(store_kind, tmp_path):
    """Figure 2 "stores them as notes with multiple attributes"; equal interactions stay apart."""
    memos = [
        Memo("met by the river", "a walk", ("walk", "river"), ("life",), "7:05 pm on 19 July, 2023"),
        Memo("piano lesson", "a lesson", ("lesson",), ("music", "study"), "2023-07-22"),
        Memo("piano lesson", "a lesson", ("lesson",), ("music", "study"), "2023-07-22"),
    ]
    talk = Conversation(memos, links={1: [0]}, store=make_store(store_kind, tmp_path))
    held = talk.add_all()
    stored = talk.store.load_snapshot().notes
    assert len({note.id for note in stored}) == 3
    assert all(note.id for note in stored)
    for memo, note, twin in zip(memos, stored, held, strict=True):
        assert attributes(note) == attributes(twin)
        assert note.links == twin.links
        assert (note.content, note.time, note.context) == (memo.content, memo.time, memo.context)
        assert (note.keywords, note.tags) == (memo.keywords, memo.tags)
        np.testing.assert_allclose(note.embedding, expected_embedding(note))
    assert stored[0].links == (stored[1].id,)
    assert stored[1].links == (stored[0].id,)


def test_one_note_in_several_boxes():
    """§3.3 Memory Evolution "exist simultaneously within multiple different boxes" (our decision).

    The hub comes with either of its partners, and the partners do not come with each other.
    """
    memos = [Memo("one piano"), Memo("two garden"), Memo("hub piano garden")]
    talk = Conversation(memos, links={2: [0, 1]})
    one, two, hub = talk.add_all()
    assert (one.links, two.links) == ((hub.id,), (hub.id,))
    for query, partner in (("piano", one), ("garden", two)):
        found = talk.memory.retrieve(query, k=1)
        assert [hit.note.id for hit in found] == [partner.id, hub.id]
        assert [hit.is_linked for hit in found] == [False, True]
    found = talk.memory.retrieve("piano garden", k=1)
    assert found[0].note.id == hub.id
    assert {hit.note.id for hit in found[1:]} == {one.id, two.id}


@pytest.mark.parametrize(
    ("linked", "strengthened", "expected"),
    [
        pytest.param([0, 0, 1], [], [0, 1], id="repeated_id"),
        pytest.param(["unknown", 1], [], [1], id="unknown_id"),
        pytest.param([0], [0, 1], [0, 1], id="strengthen_adds"),
        pytest.param([], [0, "unknown"], [0], id="strengthen_unknown_id"),
    ],
)
def test_each_box_is_joined_once(linked, strengthened, expected):
    """§3.3 Memory Evolution Decided: stored on both notes, ids that were not shown are dropped."""
    more = evolution(actions=["strengthen"], suggested_connections=strengthened)
    memos = [Memo("one river"), Memo("two river"), Memo("hub river")]
    notes = Conversation(memos, links={2: linked}, evolutions={2: more}).add_all()
    assert positions(notes, notes[2].links) == expected
    assert [positions(notes, note.links) for note in notes[:2]] == [
        [2] if place in expected else [] for place in range(2)
    ]


# Cosine with the new note "river": 0, 3/sqrt(10), 1/sqrt(2), 1.
GRADED = ["n0 stone", "n1 river river river stone", "n2 river stone", "n3 river"]


@pytest.mark.parametrize(
    ("neighbor_count", "nearest"),
    [(1, [3]), (2, [1, 3]), (3, [1, 2, 3]), (4, [0, 1, 2, 3]), (9, [0, 1, 2, 3])],
)
def test_candidates_are_the_most_similar_notes(neighbor_count, nearest):
    """§3.2 "semantic embedding for similarity-based retrieval" picks what the link call sees."""
    talk = Conversation(
        [Memo(content) for content in [*GRADED, "new river"]],
        links={4: [0, 1, 2, 3]},
        neighbor_count=neighbor_count,
    )
    notes = talk.add_all()
    prompt = talk.prompts("link")[-1]
    assert [place for place, content in enumerate(GRADED) if content in prompt] == nearest
    assert positions(notes, notes[4].links) == nearest


def test_embedding_comes_before_the_link_call():
    """§3.2 "we first leverage its semantic embedding": analysis, embedding, then the links."""
    from amem.notes.note import embedding_text

    memo = Memo("new river", "about water", ("water",), ("nature",))
    talk = Conversation([Memo("old river"), memo])
    talk.add(0)
    talk.events.clear()
    talk.add(1)
    text = embedding_text(memo.content, memo.keywords, memo.tags, memo.context)
    order = [("model", "analysis"), ("encode", text), ("model", "link")]
    places = [talk.events.index(event) for event in order]
    assert places == sorted(places)


def test_each_neighbor_gets_its_own_update():
    """§3.3 "whether to update its context, keywords, and tags" (our decision).

    Entry j belongs to the j-th neighbour in the prompt; a note outside the set stays.
    """
    contents = ["n0 river", "n1 river stone", "n2 garden"]
    update = evolution(
        actions=["update_neighbor"],
        new_context_neighborhood=["context A", "context B"],
        new_tags_neighborhood=[["tag A", "tag AA"], ["tag B"]],
        new_keywords_neighborhood=[["key A"], ["key B", "key BB"]],
    )
    talk = Conversation(
        [Memo(content) for content in [*contents, "new river"]],
        evolutions={3: update},
        neighbor_count=2,
    )
    for position in range(3):
        talk.add(position)
    before = talk.memory.notes
    talk.add(3)
    after = talk.memory.notes
    prompt = talk.prompts("evolution")[-1]
    assert contents[2] not in prompt
    first, second = sorted((0, 1), key=lambda place: prompt.index(contents[place]))
    updated = [(after[n].context, after[n].tags, after[n].keywords) for n in (first, second)]
    assert updated == [
        ("context A", ("tag A", "tag AA"), ("key A",)),
        ("context B", ("tag B",), ("key B", "key BB")),
    ]
    assert attributes(after[2]) == attributes(before[2])
    for old, new in zip(before, after[:3], strict=True):
        assert (new.id, new.content, new.time) == (old.id, old.content, old.time)


ALL_FIELDS = {
    "new_context_neighborhood": ["new context"],
    "new_tags_neighborhood": [["new tag"]],
    "new_keywords_neighborhood": [["new key"]],
}


@pytest.mark.parametrize(
    ("fields", "changed"),
    [
        pytest.param(ALL_FIELDS, {"context", "tags", "keywords"}, id="all"),
        pytest.param({"new_context_neighborhood": ["new context"]}, {"context"}, id="context"),
        pytest.param({"new_tags_neighborhood": [["new tag"]]}, {"tags"}, id="tags"),
        pytest.param({"new_keywords_neighborhood": [["new key"]]}, {"keywords"}, id="keywords"),
        pytest.param(
            {
                "new_context_neighborhood": [""],
                "new_tags_neighborhood": [[]],
                "new_keywords_neighborhood": [[]],
            },
            set(),
            id="empty_entries",
        ),
        pytest.param(
            {name: [*entries, *entries] for name, entries in ALL_FIELDS.items()},
            {"context", "tags", "keywords"},
            id="surplus_entries",
        ),
    ],
)
def test_fields_are_decided_one_by_one(fields, changed):
    """§3.3 "update its context, keywords, and tags": an empty or missing entry changes nothing."""
    update = evolution(actions=["update_neighbor"], **fields)
    old, new = Conversation([Memo("old river"), Memo("new river")], evolutions={1: update}).add_all()
    fresh = {"context": "new context", "tags": ("new tag",), "keywords": ("new key",)}
    memo = Memo("old river")
    for name, value in fresh.items():
        assert getattr(old, name) == (value if name in changed else getattr(memo, name))
        assert getattr(new, name) == getattr(memo, name)


def test_reply_without_the_keywords_field():
    """§3.3 Decided: when the added field is absent the keywords stay."""
    reply = evolution(actions=["update_neighbor"], **ALL_FIELDS)
    del reply["new_keywords_neighborhood"]
    memos = [Memo("old river"), Memo("new river")]
    old = Conversation(memos, evolutions={1: reply}).add_all()[0]
    assert (old.context, old.tags) == ("new context", ("new tag",))
    assert old.keywords == memos[0].keywords


@pytest.mark.parametrize(
    ("should_evolve", "actions"),
    [
        (False, ["update_neighbor"]),
        (True, []),
        (True, ["strengthen"]),
        (True, ["merge", "prune"]),
    ],
)
def test_neighbor_stays_when_not_chosen(should_evolve, actions):
    """§3.3 "determines whether to update": lists without the decision change no neighbour."""
    reply = evolution(should_evolve=should_evolve, actions=actions, **ALL_FIELDS)
    talk = Conversation([Memo("old river"), Memo("new river")], evolutions={1: reply})
    talk.add(0)
    before = talk.memory.notes[0]
    talk.add(1)
    assert attributes(talk.memory.notes[0]) == attributes(before)


@STORES
def test_evolved_note_replaces_the_original(store_kind, tmp_path):
    """§3.3 "replaces the original memory" (our decision): same place, new embedding."""
    update = evolution(
        actions=["update_neighbor"],
        new_context_neighborhood=["now ocean"],
        new_tags_neighborhood=[["garden"]],
        new_keywords_neighborhood=[["stone"]],
    )
    talk = Conversation(
        [Memo("aa river"), Memo("bb music"), Memo("cc river")],
        links={2: [0]},
        evolutions={2: update},
        neighbor_count=1,
        store=make_store(store_kind, tmp_path),
    )
    first_ids = [talk.add(0).id, talk.add(1).id]
    talk.add(2)
    for notes in (talk.memory.notes, talk.store.load_snapshot().notes, talk.open().notes):
        assert [note.content for note in notes] == ["aa river", "bb music", "cc river"]
        assert [note.id for note in notes[:2]] == first_ids
        evolved = notes[0]
        assert (evolved.context, evolved.tags) == ("now ocean", ("garden",))
        assert evolved.keywords == ("stone",)
        assert evolved.links == (notes[2].id,)
        # river, stone, music, garden, piano, ocean
        np.testing.assert_allclose(evolved.embedding, [1, 1, 0, 1, 0, 1])


def test_retrieval_and_next_calls_use_the_evolved_note():
    """§3.3 "then replaces the original memory": the old version is not found or shown again."""
    update = evolution(actions=["update_neighbor"], new_context_neighborhood=["ocean trip"])
    talk = Conversation(
        [Memo("aa", "piano evening"), Memo("bb", "piano garden"), Memo("cc", "ocean")],
        evolutions={1: update},
    )
    talk.add(0)
    talk.add(1)
    old, new = talk.memory.notes
    assert [hit.note.id for hit in talk.memory.retrieve("ocean", k=1)] == [old.id]
    assert [hit.note.id for hit in talk.memory.retrieve("piano", k=1)] == [new.id]
    talk.add(2)
    prompt = talk.prompts("link")[-1]
    assert "ocean trip" in prompt
    assert "piano evening" not in prompt


def test_new_note_with_new_tags_is_embedded_again():
    """§3.3 Decided: the embedding follows the tags of the new note too."""
    more = evolution(actions=["strengthen"], tags_to_update=["ocean", "stone"])
    talk = Conversation([Memo("old river"), Memo("new river")], evolutions={1: more})
    note = talk.add_all()[1]
    assert note.tags == ("ocean", "stone")
    np.testing.assert_allclose(note.embedding, [1, 1, 0, 0, 0, 1])
    np.testing.assert_allclose(talk.store.load_snapshot().notes[1].embedding, note.embedding)


@pytest.mark.parametrize(
    "content",
    [
        pytest.param("line one river\nline two\ttab", id="lines"),
        pytest.param("안녕 river 데이브 🎹", id="unicode"),
        pytest.param('{context} {keywords} {0} {{x}} %s "river" \\n', id="template_marks"),
    ],
)
def test_any_text_is_kept_word_for_word(content):
    """§6 Limitations "focuses on text-based interactions": the text reaches model and store unchanged."""
    talk = Conversation([Memo("old river"), Memo(content)])
    notes = talk.add_all()
    assert notes[1].content == content
    assert content in talk.prompts("analysis")[1]
    assert content in talk.prompts("link")[-1]


@pytest.mark.parametrize("value", [None, 7, b"river", ["river"], {"image": "river.png"}])
@pytest.mark.parametrize("entry", ["add", "retrieve", "answer"])
def test_input_that_is_not_text_is_refused(entry, value):
    """§6 Limitations "implementation focuses on text-based interactions": refused before any model call."""
    talk = Conversation([Memo("old river")])
    talk.add(0)
    calls = len(talk.model.requests)
    arguments = (value, "today") if entry == "add" else (value,)
    with pytest.raises((TypeError, ValueError)):
        getattr(talk.memory, entry)(*arguments)
    assert len(talk.model.requests) == calls
    assert [note.content for note in talk.memory.notes] == ["old river"]
