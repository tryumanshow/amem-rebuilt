"""The agentic memory as the paper describes it: notes, links, evolution, retrieval, variants."""

import dataclasses
import json

import numpy as np
import pytest
from helpers_agentic_memory import (
    FakeOpenAIClient,
    RecordingEncoder,
    StepModel,
    all_facts,
    construction,
    cosine,
    encode_text,
    evolution,
    evolve_all,
    facts,
    link_to_all,
    make_memory,
    sent_format,
)
from hypothesis import given, settings
from hypothesis import strategies as st

TIME = "8:20 am on 14 November, 2023"
PHOTO = "Speaker Norasays : I started photography this autumn, and it is all I think about."
MUSIC = "Speaker Emilsays : My songs now mix a cello with bright electronic drum sounds."
WORDS = st.lists(
    st.sampled_from(["apple", "river", "cloud", "stone", "music", "photo", "garden", "winter"]), min_size=1, max_size=5
)
TEXTS = WORDS.map(" ".join)
ATTRIBUTES = st.fixed_dictionaries({"keywords": WORDS, "context": TEXTS, "tags": WORDS})


# §1 Introduction: the structure is decided by the model, not by fixed operations


@pytest.mark.parametrize("chosen", [(), (0,), (1,), (0, 1)])
def test_links_follow_the_decision_of_the_model(chosen):
    """§1 Introduction "enables dynamic memory structuring without relying on static": other links."""
    model = StepModel()
    memory = make_memory(model)
    first = [memory.add(PHOTO, TIME), memory.add(MUSIC, TIME)]
    model.replies["link"] = {"suggested_connections": [first[i].id for i in chosen]}
    added = memory.add("A third interaction.", TIME)
    assert set(added.links) == {first[i].id for i in chosen}


@pytest.mark.parametrize("should_evolve", [True, False])
def test_stored_notes_change_only_when_the_model_decides(should_evolve):
    """§1 Introduction "enables dynamic memory structuring": the same reply counts only with should_evolve."""
    model = StepModel()
    memory = make_memory(model)
    old = memory.add(PHOTO, TIME)
    model.replies["evolution"] = lambda request: {**evolve_all(request), "should_evolve": should_evolve}
    added = memory.add(MUSIC, TIME)
    now = memory.notes[0]
    assert (now.id, now.content, now.time) == (old.id, PHOTO, TIME)
    if should_evolve:
        assert (now.context, now.tags, now.keywords) == ("Evolved context.", ("evolved tag",), ("evolved keyword",))
        assert added.tags == ("evolved own tag",)
    else:
        assert facts(now) == facts(old)
        assert added.tags == ("tag1b", "tag1a", "tag1c")


# §1 Introduction: text attributes and an embedding for similarity matching


def test_note_holds_text_attributes_and_a_vector():
    """§1 Introduction "structured textual attributes including several attributes and embedding vectors"."""
    note = make_memory().add(PHOTO, TIME)
    assert isinstance(note.context, str)
    for words in (note.keywords, note.tags):
        assert isinstance(words, tuple)
        assert len(words) == 3
        assert all(isinstance(word, str) for word in words)
    assert note.embedding.dtype == np.float32
    assert note.embedding.shape == encode_text("x").shape


def test_the_stored_vector_is_the_one_that_is_matched():
    """§1 Introduction "embedding vectors for similarity matching": scores come from the vector of the note."""
    memory = make_memory()
    memory.add(PHOTO, TIME)
    memory.add(MUSIC, TIME)
    found = memory.retrieve("electronic songs", k=2)
    assert len(found) == 2
    for hit in found:
        assert hit.similarity == pytest.approx(cosine(encode_text("electronic songs"), hit.note.embedding), abs=1e-5)


@pytest.mark.parametrize(
    "vectors",
    [[], [[float("nan"), 1.0]], [[float("inf"), 1.0]], [[[1.0, 2.0], [3.0, 4.0]]]],
    ids=["no vector", "nan", "infinite", "matrix"],
)
def test_unusable_vector_is_an_encoder_error(vectors):
    """§1 Introduction "embedding vectors for similarity matching": one that cannot be matched is refused."""
    from amem.notes.errors import EncoderError

    memory = make_memory(encoder=RecordingEncoder(lambda texts: vectors))
    with pytest.raises(EncoderError):
        memory.add(PHOTO, TIME)
    assert memory.notes == ()


def test_vector_of_another_dimension_is_an_encoder_error():
    """§1 Introduction "embedding vectors for similarity matching": all vectors have one dimension."""
    from amem.notes.errors import EncoderError

    encoder = RecordingEncoder()
    memory = make_memory(encoder=encoder)
    memory.add(PHOTO, TIME)
    before = all_facts(memory)
    encoder.encode_all = lambda texts: [np.ones(3, dtype=np.float32) for _ in texts]
    with pytest.raises(EncoderError):
        memory.add(MUSIC, TIME)
    assert all_facts(memory) == before


# Figure 2: the note attributes of Figure 2


@pytest.mark.parametrize("time", [TIME, "7:05 pm on 19 July, 2023", "2023-10-05T09:00:00+09:00"])
def test_timestamp_is_kept_as_given(time):
    """Figure 2 "Note Attributes: Timestamp": the note carries the time of its interaction."""
    memory = make_memory()
    assert memory.add(PHOTO, time).time == time
    assert memory.notes[0].time == time


def test_each_note_keeps_its_own_timestamp_through_evolution():
    """Figure 2 "Note Attributes: Timestamp": evolution does not touch the time."""
    memory = make_memory(StepModel(link=link_to_all, evolution=evolve_all))
    times = ["1 May 2023", "2 May 2023", "2 May 2023", "1 April 2023"]
    for i, time in enumerate(times):
        memory.add(f"Interaction {i}.", time)
    assert [note.time for note in memory.notes] == times


def test_attributes_come_from_the_reply_in_its_order():
    """Figure 2 "Context Keywords Tags Embedding": each attribute holds its own part of the reply."""
    reply = {
        "keywords": ["photography", "scenery", "hobby"],
        "context": "The speaker enjoys photography, their new hobby.",
        "tags": ["leisure", "conversation", "hobby"],
    }
    note = make_memory(StepModel(analysis=reply)).add(PHOTO, TIME)
    assert note.context == "The speaker enjoys photography, their new hobby."
    assert note.keywords == ("photography", "scenery", "hobby")
    assert note.tags == ("leisure", "conversation", "hobby")
    assert np.linalg.norm(note.embedding) > 0


@pytest.mark.parametrize("kind", ["process", "file"])
def test_attributes_survive_in_the_store(kind, tmp_path):
    """Figure 2 "Context Keywords Tags Embedding": a second memory on the store sees the same notes."""
    from amem.stores.note_store import InMemoryNoteStore
    from amem.stores.sqlite_store import SqliteNoteStore

    path = tmp_path / "notes.db"
    store = InMemoryNoteStore() if kind == "process" else SqliteNoteStore(path)
    memory = make_memory(StepModel(link=link_to_all, evolution=evolve_all), store=store)
    for content in (PHOTO, MUSIC, "A third interaction."):
        memory.add(content, TIME)
    again = make_memory(store=store if kind == "process" else SqliteNoteStore(path))
    assert len(again.notes) == 3
    assert all_facts(again) == all_facts(memory)


# Figure 2: note construction, link generation, memory evolution


def test_storage_runs_three_parts_in_order():
    """Figure 2 "comprises three integral parts in memory storage": construct, link, evolve."""
    model = StepModel()
    memory = make_memory(model)
    memory.add(PHOTO, TIME)
    assert model.steps[0] == "analysis"
    model.requests.clear()
    memory.add(MUSIC, TIME)
    assert model.steps == ["analysis", "link", "evolution"]


def test_later_parts_receive_the_constructed_note():
    """Figure 2 "three integral parts in memory storage": each part works on the result of the last."""
    model = StepModel()
    memory = make_memory(model)
    memory.add(PHOTO, TIME)
    memory.add(MUSIC, TIME)
    for request in model.requests[-2:]:
        for text in (MUSIC, "Summary number 1.", "keyword1a", PHOTO, "Summary number 0."):
            assert text in request.prompt


def test_retrieval_is_not_a_part_of_storage():
    """Figure 2 "three integral parts in memory storage": reading asks no model and changes no note."""
    model = StepModel()
    memory = make_memory(model)
    memory.add(PHOTO, TIME)
    memory.add(MUSIC, TIME)
    before = all_facts(memory)
    model.requests.clear()
    assert len(memory.retrieve("photography", k=2)) == 2
    assert model.requests == []
    assert all_facts(memory) == before


@pytest.mark.parametrize("step", ["analysis", "link", "evolution"])
def test_a_part_without_a_usable_reply_stores_nothing(step):
    """Figure 2 "three integral parts in memory storage": no note is stored with a part missing."""
    from amem.notes.errors import ModelReplyError

    model = StepModel()
    memory = make_memory(model)
    memory.add(PHOTO, TIME)
    before = all_facts(memory)
    model.replies[step] = "this is not JSON"
    with pytest.raises(ModelReplyError):
        memory.add(MUSIC, TIME)
    assert all_facts(memory) == before


# §3.3 Memory Evolution: search with the embedding of the query


def test_best_matches_come_first():
    """§3.3 Memory Evolution "search the memory database for relevant matches": ranked by similarity to the query."""
    reply = {"keywords": ["x"], "context": "x", "tags": ["x"]}
    memory = make_memory(StepModel(analysis=reply))
    contents = ["guitar", "camera lens tripod", "camera guitar piano drums", "camera lens piano"]
    for content in contents:
        memory.add(content, TIME)
    found = memory.retrieve("camera lens tripod", k=3)
    assert [hit.note.content for hit in found] == [contents[1], contents[3], contents[2]]
    assert [hit.is_linked for hit in found] == [False] * 3
    assert found[0].similarity > found[1].similarity > found[2].similarity


@pytest.mark.parametrize(("k", "count"), [(1, 1), (2, 2), (3, 3), (4, 3), (100, 3)])
def test_number_of_matches(k, count):
    """§3.3 Memory Evolution "search the memory database for relevant matches": k notes, or all if fewer."""
    memory = make_memory()
    for i in range(3):
        memory.add(f"Interaction {i}.", TIME)
    found = memory.retrieve("Interaction 1.", k=k)
    assert len(found) == count
    assert len({hit.note.id for hit in found}) == count


def test_empty_database_has_no_match():
    """§3.3 Memory Evolution "search the memory database for relevant matches": nothing stored, nothing found."""
    assert make_memory().retrieve("photography", k=5) == ()


def test_search_covers_notes_stored_before_this_object():
    """§3.3 Memory Evolution "search the memory database": the database, not only what this object has added."""
    from amem.stores.note_store import InMemoryNoteStore

    store = InMemoryNoteStore()
    old = make_memory(store=store).add(PHOTO, TIME)
    memory = make_memory(store=store)
    new = memory.add(MUSIC, TIME)
    assert {hit.note.id for hit in memory.retrieve("photography", k=2)} == {old.id, new.id}


def test_search_uses_the_evolved_note():
    """§3.3 Memory Evolution "search the memory database for relevant matches": matches what is stored now."""
    model = StepModel()
    memory = make_memory(model, neighbor_count=1)
    old = memory.add(PHOTO, TIME)
    before = memory.retrieve("evolved keyword", k=1)[0]
    model.replies["evolution"] = evolve_all
    memory.add(MUSIC, TIME)
    after = {hit.note.id: hit for hit in memory.retrieve("evolved keyword", k=2)}[old.id]
    assert after.note.context == "Evolved context."
    assert after.similarity > before.similarity


# §3.1: what a note is


@pytest.mark.parametrize("content", [PHOTO, '두 줄\n\n{braces} "quotes" and émigré', "  spaces around  ", "a"])
def test_note_joins_the_interaction_and_the_understanding_of_the_model(content):
    """§3.1 "capture both explicit information and": content and time stay as given."""
    model = StepModel()
    note = make_memory(model).add(content, TIME)
    assert (note.content, note.time) == (content, TIME)
    assert (note.context, note.keywords[0], note.tags[0]) == ("Summary number 0.", "keyword0b", "tag0b")
    assert model.steps[0] == "analysis"
    assert content in model.requests[0].prompt
    assert TIME in model.requests[0].prompt


def test_every_interaction_makes_a_note():
    """§3.1 "we construct structured memory notes": the same words twice are two interactions."""
    memory = make_memory()
    first, second = memory.add(PHOTO, TIME), memory.add(PHOTO, TIME)
    assert first.id != second.id
    assert [note.id for note in memory.notes] == [first.id, second.id]


def test_note_has_seven_components():
    """Eq. 1 "Each memory note mi in our collection": c, t, K, G, X, e, L, and an id."""
    from amem.notes.note import Note

    names = {field.name for field in dataclasses.fields(Note)}
    assert names == {"id", "content", "time", "keywords", "tags", "context", "embedding", "links"}


@settings(max_examples=40, deadline=None)
@given(turns=st.lists(st.tuples(TEXTS, TEXTS, ATTRIBUTES), min_size=1, max_size=6))
def test_collection_holds_one_full_note_per_interaction(turns):
    """Eq. 1 "Each memory note mi in our collection": M = {m1 .. mN}, all seven components set."""
    model = StepModel(link=link_to_all)
    memory = make_memory(model)
    assert memory.notes == ()
    for n, (content, time, attributes) in enumerate(turns, start=1):
        model.replies["analysis"] = attributes
        added = memory.add(content, time)
        assert len(memory.notes) == n
        assert facts(memory.notes[-1]) == facts(added)
    ids = [note.id for note in memory.notes]
    assert len(set(ids)) == len(turns)
    for note, (content, time, attributes) in zip(memory.notes, turns, strict=True):
        assert (note.content, note.time, note.context) == (content, time, attributes["context"])
        assert note.keywords == tuple(attributes["keywords"])
        assert note.tags == tuple(attributes["tags"])
        assert note.embedding.shape == encode_text("x").shape
        assert set(note.links) == set(ids) - {note.id}


def test_links_are_a_set_of_stored_notes():
    """§3.1 "maintains the set of linked memories": no repeats, only notes that exist."""
    model = StepModel()
    memory = make_memory(model)
    first, second = memory.add(PHOTO, TIME), memory.add(MUSIC, TIME)
    model.replies["link"] = {"suggested_connections": [second.id, "no such note", second.id, first.id]}
    added = memory.add("A third interaction.", TIME)
    assert sorted(added.links) == sorted([first.id, second.id])


def test_first_note_has_no_links():
    """§3.1 "maintains the set of linked memories": with no other memory the set is empty."""
    model = StepModel(link={"suggested_connections": ["1"]}, evolution=evolve_all)
    assert make_memory(model).add(PHOTO, TIME).links == ()


def test_content_stays_the_original_under_evolution():
    """§3.1 "represents the original interaction content": links and evolution never rewrite it."""
    memory = make_memory(StepModel(link=link_to_all, evolution=evolve_all))
    contents = [PHOTO, MUSIC, "A third interaction.", "A fourth interaction."]
    for content in contents:
        memory.add(content, TIME)
    assert [note.content for note in memory.notes] == contents


# Eq. 3


@settings(max_examples=60, deadline=None)
@given(content=TEXTS, attributes=ATTRIBUTES, time=st.sampled_from([TIME, "2023-10-05", "noon"]))
def test_embedding_is_the_encoded_concatenation(content, attributes, time):
    """Eq. 3 "encapsulates all textual components of the note": f_enc of c, K, G, X, without t."""
    from amem.notes.note import embedding_text

    encoder = RecordingEncoder()
    note = make_memory(StepModel(analysis=attributes), encoder).add(content, time)
    text = embedding_text(content, attributes["keywords"], attributes["tags"], attributes["context"])
    assert text in encoder.texts
    assert time not in text
    np.testing.assert_allclose(note.embedding, encode_text(text), rtol=1e-6)


def test_components_are_joined_in_the_order_of_the_equation():
    """Eq. 3 "encapsulates all textual components of the note": c, K, G, X once, in order."""
    from amem.notes.note import embedding_text

    parts = ["contentword", "keyone", "keytwo", "tagone", "tagtwo", "contextword"]
    text = embedding_text("contentword", ["keyone", "keytwo"], ["tagone", "tagtwo"], "contextword")
    assert [text.count(part) for part in parts] == [1] * 6
    places = [text.index(part) for part in parts]
    assert places == sorted(places)


def test_embedding_is_computed_again_after_evolution():
    """Eq. 3, Decided: new keywords, tags or context mean a new vector, for both notes."""
    from amem.notes.note import embedding_text

    model = StepModel()
    memory = make_memory(model)
    old = memory.add(PHOTO, TIME)
    model.replies["evolution"] = evolve_all
    memory.add(MUSIC, TIME)
    assert memory.notes[0].embedding.tolist() != old.embedding.tolist()
    for note in memory.notes:
        text = embedding_text(note.content, note.keywords, note.tags, note.context)
        np.testing.assert_allclose(note.embedding, encode_text(text), rtol=1e-6)


# Eq. 6


@settings(max_examples=50, deadline=None)
@given(data=st.data(), stored=st.integers(1, 6), neighbor_count=st.integers(1, 7))
def test_links_of_the_new_note_come_from_its_neighbours(data, stored, neighbor_count):
    """Eq. 6 "the link set of memory mn update like": our decision, the reply links m_n."""
    model = StepModel()
    memory = make_memory(model, neighbor_count=neighbor_count)
    contents = [f"item-{i} {data.draw(TEXTS)}" for i in range(stored)]
    ids = [memory.add(content, TIME).id for content in contents]
    picked = data.draw(st.sets(st.sampled_from(ids)))
    model.replies["link"] = {"suggested_connections": sorted(picked)}
    model.requests.clear()
    added = memory.add("newest " + data.draw(TEXTS), TIME)

    prompt = next(request.prompt for request in model.requests if request.step == "link")
    assert added.content in prompt
    shown = {note_id for note_id, content in zip(ids, contents, strict=True) if content.split()[0] in prompt}
    assert len(shown) == min(neighbor_count, stored)
    assert set(added.links) == picked & shown
    for note in memory.notes[:-1]:
        assert (added.id in note.links) == (note.id in picked & shown)


# Eq. 8


@settings(max_examples=50, deadline=None)
@given(query=TEXTS, contents=st.lists(TEXTS, min_size=1, max_size=5))
def test_query_goes_through_the_encoder_of_the_notes(query, contents):
    """Eq. 8 "using the same text encoder used for memory notes": e_q = f_enc(q), q unchanged."""
    encoder = RecordingEncoder()
    memory = make_memory(encoder=encoder)
    for content in contents:
        memory.add(content, TIME)
    encoder.texts.clear()
    found = memory.retrieve(query, k=len(contents))
    assert encoder.texts == [query]
    expected = sorted((cosine(encode_text(query), note.embedding) for note in memory.notes), reverse=True)
    assert [hit.similarity for hit in found] == pytest.approx(expected, abs=1e-5)


def test_text_of_a_note_as_query_matches_it_fully():
    """Eq. 8 "using the same text encoder": the same text gives the same vector, similarity 1."""
    from amem.notes.note import embedding_text

    memory = make_memory()
    memory.add(MUSIC, TIME)
    note = memory.add(PHOTO, TIME)
    hit = memory.retrieve(embedding_text(note.content, note.keywords, note.tags, note.context), k=1)[0]
    assert hit.note.id == note.id
    assert hit.similarity == pytest.approx(1.0, abs=1e-5)


def test_question_is_encoded_as_the_query():
    """Eq. 8 "Given a query text q from the current interaction": a question is such a query."""
    encoder = RecordingEncoder()
    memory = make_memory(encoder=encoder)
    memory.add(PHOTO, TIME)
    encoder.texts.clear()
    question = "Which hobby did Nora start in October 2023?"
    answer = memory.answer(question, k=1)
    assert question in encoder.texts
    assert [hit.note.content for hit in answer.retrieved] == [PHOTO]


# §4.2 Implementation Details: structured output of the GPT models


@pytest.mark.parametrize("form", ["NoteAnalysis", "LinkDecision", "EvolutionDecision", "AnswerReply"])
def test_call_carries_the_schema_of_the_step(form):
    """§4.2 Implementation Details "we utilize the official structured output API": a strict JSON schema is sent."""
    from amem.language import replies
    from amem.language.contracts import ModelRequest
    from amem.providers.openai_model import OpenAIModel

    schema = replies.response_schema(getattr(replies, form))
    client = FakeOpenAIClient('{"some": "json"}')
    request = ModelRequest(step="analysis", prompt="The whole prompt.", note_ids=(), response_schema=schema)
    reply = OpenAIModel("gpt-4o-mini", client=client).complete(request)

    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["model"] == "gpt-4o-mini"
    assert "The whole prompt." in json.dumps(call.get("messages", call.get("input")))
    sent = sent_format(call)
    assert sent["strict"] is True
    assert sent["name"]
    assert set(sent["schema"]["properties"]) == set(schema["properties"])
    # strict mode of the API: every property required, no others allowed
    assert set(sent["schema"]["required"]) == set(schema["properties"])
    assert sent["schema"]["additionalProperties"] is False
    assert reply.text == '{"some": "json"}'
    assert reply.model_name in {"gpt-served", "gpt-4o-mini"}
    assert (reply.input_tokens, reply.output_tokens) == (11, 7)


@pytest.mark.parametrize(
    ("text", "finish_reason", "refusal"),
    [('{"keywords": ["a"', "length", None), ("", "stop", None), (None, "stop", None), (None, "stop", "I cannot.")],
    ids=["cut off", "empty", "no text", "refusal"],
)
def test_call_without_a_full_reply_is_an_error(text, finish_reason, refusal):
    """§4.2 Implementation Details "official structured output API": a cut, empty or refused reply is not in the schema."""
    from amem.language.contracts import ModelRequest
    from amem.language.replies import NoteAnalysis, response_schema
    from amem.notes.errors import AmemError
    from amem.providers.openai_model import OpenAIModel

    model = OpenAIModel("gpt-4o", client=FakeOpenAIClient(text, finish_reason, refusal))
    request = ModelRequest(
        step="analysis", prompt="Prompt.", note_ids=(), response_schema=response_schema(NoteAnalysis)
    )
    with pytest.raises(AmemError):
        model.complete(request)


def test_every_step_of_the_memory_uses_structured_output():
    """§4.2 Implementation Details "For GPT models, we utilize the official": storing and answering too."""
    from amem.providers.openai_model import OpenAIModel

    def reply_text(call):
        fields = set(sent_format(call)["schema"]["properties"])
        if "answer" in fields:
            return '{"answer": "photography"}'
        if "should_evolve" in fields:
            return json.dumps(evolution())
        if "suggested_connections" in fields:
            return '{"suggested_connections": []}'
        return '{"keywords": ["hobby"], "context": "A hobby.", "tags": ["leisure"]}'

    client = FakeOpenAIClient(reply_text)
    memory = make_memory(OpenAIModel("gpt-4o-mini", client=client))
    memory.add(PHOTO, TIME)
    memory.add(MUSIC, TIME)
    assert memory.answer("Which hobby did Nora start?", k=1).text == "photography"
    assert [note.keywords for note in memory.notes] == [("hobby",), ("hobby",)]
    assert len(client.calls) >= 5
    assert all(sent_format(call)["strict"] is True for call in client.calls)


# Table 3: the modules of Table 3 and the base memory


@pytest.mark.parametrize(
    ("variant", "steps"),
    [
        ("full", ["analysis", "link", "evolution"]),
        ("without_evolution", ["analysis", "link"]),
        ("without_links_and_evolution", ["analysis"]),
    ],
)
def test_removed_modules_do_not_run(variant, steps):
    """Table 3 "experiments where specific modules were removed": no call and no effect of LG or ME."""
    model = StepModel(link=link_to_all, evolution=evolve_all)
    memory = make_memory(model, variant=variant)
    old = memory.add(PHOTO, TIME)
    model.requests.clear()
    added = memory.add(MUSIC, TIME)
    assert model.steps == steps

    linked = "link" in steps
    assert added.links == ((old.id,) if linked else ())
    assert memory.notes[0].links == ((added.id,) if linked else ())
    evolved = "evolution" in steps
    assert memory.notes[0].context == ("Evolved context." if evolved else "Summary number 0.")
    assert added.tags == (("evolved own tag",) if evolved else ("tag1b", "tag1a", "tag1c"))


def test_nothing_is_removed_by_default():
    """Table 3 "w/o indicates experiments where specific modules were removed": by default none."""
    from amem.memory.agentic_memory import AgenticMemory

    model = StepModel(link=link_to_all, evolution=evolve_all)
    memory = AgenticMemory(model, RecordingEncoder())
    memory.add(PHOTO, TIME)
    memory.add(MUSIC, TIME)
    assert model.steps[-3:] == ["analysis", "link", "evolution"]
    assert memory.notes[0].context == "Evolved context."


def test_base_memory_keeps_notes_as_constructed():
    """Figure 5 "Base Memory represents A-M EM without link generation and memory evolution"."""
    from amem.notes.note import embedding_text

    model = StepModel(link=link_to_all, evolution=evolve_all)
    memory = make_memory(model, variant="without_links_and_evolution")
    added = [memory.add(content, TIME) for content in (PHOTO, MUSIC, "A third interaction.")]
    assert model.steps == ["analysis"] * 3
    assert all_facts(memory) == [facts(note) for note in added]
    for n, note in enumerate(memory.notes):
        assert note.links == ()
        assert (note.context, note.keywords[0], note.tags[0]) == (f"Summary number {n}.", f"keyword{n}b", f"tag{n}b")
        text = embedding_text(note.content, note.keywords, note.tags, note.context)
        np.testing.assert_allclose(note.embedding, encode_text(text), rtol=1e-6)


def test_base_memory_retrieves_by_similarity_alone():
    """Figure 5 "without link generation and memory evolution": k notes and no linked ones."""
    memory = make_memory(StepModel(link=link_to_all), variant="without_links_and_evolution")
    for content in (PHOTO, MUSIC, "A third interaction."):
        memory.add(content, TIME)
    found = memory.retrieve(MUSIC, k=1)
    assert [(hit.note.content, hit.is_linked) for hit in found] == [(MUSIC, False)]


def test_base_and_full_memory_differ_only_in_the_two_modules():
    """Figure 5 "represents A-M EM without link generation": the first note is built the same way."""
    notes = [
        make_memory(StepModel(analysis=construction), variant=variant).add(PHOTO, TIME)
        for variant in ("full", "without_links_and_evolution")
    ]
    assert facts(notes[0])[1:] == facts(notes[1])[1:]
