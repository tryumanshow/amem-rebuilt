"""Spec tests: the prompts of Appendix B and the replies they ask for."""

import json

import pytest
from helpers_agentic_memory_p4 import ANALYSIS, make_memory, make_note, prompt_of, scripted_model, squash
from hypothesis import given
from hypothesis import strategies as st

PS1 = """Generate a structured analysis of the following content by:
1. Identifying the most salient keywords (focus on nouns, verbs, and key concepts)
2. Extracting core themes and contextual elements
3. Creating relevant categorical tags
Format the response as a JSON object:
{
"keywords": [ // several specific, distinct keywords that capture key concepts and terminology
// Order from most to least important
// Don't include keywords that are the name of the speaker or time
// At least three keywords, but don't be too redundant. ],
"context": // one sentence summarizing: // - Main topic/domain // - Key arguments/points
// - Intended audience/purpose ,
"tags": [ // several broad categories/themes for classification
// Include domain, format, and type tags // At least three tags, but don't be too redundant. ]
}
Content for analysis:"""

OPENING = """You are an AI memory evolution agent responsible for managing and evolving a knowledge base.
Analyze the the new memory note according to keywords and context,
also with their several nearest neighbors memory."""

# Fixed text around the slots: context, content, keywords, nearest_neighbors_memories.
PS2 = (
    OPENING + " The new memory context:",
    "content:",
    "keywords:",
    "The nearest neighbors memories:",
    """Based on this information, determine:
Should this memory be evolved? Consider its relationships with other memories.""",
)
PS3 = (
    OPENING + " Make decisions about its evolution. The new memory context:",
    "content:",
    "keywords:",
    "The nearest neighbors memories:",
    """Based on this information, determine:
1. What specific actions should be taken (strengthen, update_neighbor)?
1.1 If choose to strengthen the connection, which memory should it be connected to?
Can you give the updated tags of this memory?
1.2 If choose to update neighbor, you can update the context and tags of these memories
based on the understanding of these memories.
Tags should be determined by the content of these characteristic of these memories,
which can be used to retrieve them later and categorize them.
All the above information should be returned in a list format according to the sequence:
[[new_memory],[neighbor_memory_1],...[neighbor_memory_n]]
These actions can be combined.
Return your decision in JSON format with the following structure: {{
"should_evolve": true/false,
"actions": ["strengthen", "merge", "prune"],
"suggested_connections": ["neighbor_memory_ids"],
"tags_to_update": ["tag_1",..."tag_n"],
"new_context_neighborhood": ["new context",...,"new context"],
"new_tags_neighborhood": [["tag_1",...,"tag_n"],...["tag_1",...,"tag_n"]],
}}""",
)

NORA = {
    "time": "8:20 am on 14 November, 2023",
    "content": "Speaker Nora says : Emil, time for a talk! I finally bought a camera.",
    "context": "The hobby, photography, now shapes the mornings of the speaker.",
    "keywords": ("photography", "scenery", "conversation", "sunrise", "hobby"),
    "tags": ("hobby", "photography", "daily routine", "conversation", "leisure"),
}
EMIL = {
    "time": "7:05 pm on 19 July, 2023",
    "content": "Speaker Emil says : Good morning, Nora! The spare room is quiet enough for recording.",
    "context": "The speaker keeps working on new music at home.",
    "keywords": ("room", "acoustics", "strings", "electronic", "echo", "attic"),
    "tags": ("music", "sound", "home-studio", "evening work"),
}
NORA_LISTS = """memory keywords: ['photography', 'scenery', 'conversation', 'sunrise', 'hobby']
memory tags: ['hobby', 'photography', 'daily routine', 'conversation', 'leisure']"""
EMIL_LISTS = """memory keywords: ['room', 'acoustics', 'strings', 'electronic', 'echo', 'attic']
memory tags: ['music', 'sound', 'home-studio', 'evening work']"""

LINE = st.text(st.characters(exclude_categories=("C", "Z")), min_size=1, max_size=30)


def undashed(text):
    """The PDF text loses one list dash of Ps1, so dashes are left out of the comparison."""
    return squash(text).replace("-", "")


def cut_filled_prompt(prompt, fixed, note):
    """Check the fixed text and the slots of the new note; give keywords, neighbours and the rest."""
    text = squash(prompt)
    head = squash(fixed[0] + note.context + fixed[1] + note.content + fixed[2])
    assert text.startswith(head)
    keywords, found, rest = text[len(head) :].partition(squash(fixed[3]))
    assert found
    neighbors, found, added = rest.partition(squash(fixed[4]))
    assert found
    return keywords, neighbors, added


@given(content=LINE, time=LINE)
def test_prompt_joins_template_time_and_content(content, time):
    # Eq. 2 "prompting the LLM with carefully designed templates", order: our decision
    from amem.language.prompts import analysis_prompt

    marker = "Content for analysis:"
    head, found, tail = analysis_prompt(content, time).partition(marker)
    assert undashed(head + found) == undashed(PS1)
    assert time in tail
    assert content in tail[tail.index(time) + len(time) :]


def test_reply_fills_keywords_tags_and_context_of_the_note():
    # Eq. 2 "construction process involves prompting the LLM"
    model = scripted_model()
    memory, _, _ = make_memory(model)
    note = memory.add("music tonight", "9:00 am on 1 May, 2023")
    assert note.content == "music tonight"
    assert note.time == "9:00 am on 1 May, 2023"
    assert note.keywords == tuple(ANALYSIS["keywords"])
    assert note.tags == tuple(ANALYSIS["tags"])
    assert note.context == ANALYSIS["context"]


@pytest.mark.parametrize(
    "content", ["plain words", "first line\nsecond line", 'braces {content} {time} {} and "quotes"']
)
def test_add_sends_ps1_and_then_the_interaction(content):
    # Appendix B.1 "Generate a structured analysis of the following content", our decision
    model = scripted_model()
    memory, _, _ = make_memory(model)
    memory.add(content, "noon on 2 June, 2023")
    prompt = prompt_of(model, "analysis")
    assert undashed(prompt).startswith(undashed(PS1))
    tail = prompt.partition("Content for analysis:")[2]
    assert content in tail.partition("noon on 2 June, 2023")[2]


def test_analysis_schema_names_the_three_fields():
    # Appendix B.1 "Format the response as a JSON object"
    model = scripted_model()
    memory, _, _ = make_memory(model)
    memory.add("music", "noon")
    schema = model.requests[0].response_schema
    assert set(schema["properties"]) == {"keywords", "context", "tags"}


def test_reply_keeps_the_order_of_keywords():
    # Appendix B.1 "Order from most to least important"
    from amem.language.replies import NoteAnalysis, parse_reply

    reply = {"keywords": ["zebra", "apple", "mango"], "context": "One sentence.", "tags": ["b", "a", "c"]}
    parsed = parse_reply(json.dumps(reply), NoteAnalysis)
    assert (parsed.keywords, parsed.context, parsed.tags) == (
        ["zebra", "apple", "mango"],
        "One sentence.",
        ["b", "a", "c"],
    )


@pytest.mark.parametrize(
    "text",
    [
        "",
        "no json here",
        '{"keywords": ["a", "b", "c"], "context": "cut',
        '["a", "b", "c"]',
        '{"keywords": ["a", "b", "c"], "tags": ["d", "e", "f"]}',
        '{"keywords": [1, null, "c"], "context": "x", "tags": ["d", "e", "f"]}',
    ],
    ids=["empty", "prose", "cut-off", "list", "no-context", "wrong-type"],
)
def test_reply_outside_the_form_is_refused(text):
    # Appendix B.1 "Format the response as a JSON object"
    from amem.language.replies import NoteAnalysis, parse_reply
    from amem.notes.errors import ModelReplyError

    with pytest.raises(ModelReplyError):
        parse_reply(text, NoteAnalysis)


@pytest.mark.parametrize("content", ["plain content", "literal {keywords} and {context} stay"])
@pytest.mark.parametrize("names", [("alpha",), ("alpha", "beta", "gamma")])
def test_link_prompt_is_ps2_with_neighbors_and_reply_form(content, names):
    # §3.2 "analyze potential connections" through "potential common attributes"
    # Appendix B.2 "Should this memory be evolved?", Decided: Ps2, then our lines with the reply form
    from amem.language.prompts import link_prompt

    note = make_note("fresh", content=content)
    neighbors = [make_note(name) for name in names]
    keywords, shown, added = cut_filled_prompt(link_prompt(note, neighbors), PS2, note)
    assert all(keyword in keywords for keyword in note.keywords)
    for neighbor in neighbors:
        parts = (neighbor.id, neighbor.content, neighbor.context, *neighbor.keywords, *neighbor.tags)
        assert [part for part in parts if squash(part) not in shown] == []
    assert "suggested_connections" in added


def test_add_sends_the_link_prompt_of_the_new_note():
    # Appendix B.2 "The new memory context", Decided: a separate link call
    model = scripted_model()
    memory, _, _ = make_memory(model, [make_note("alpha")])
    note = memory.add("music", "noon")
    _, shown, _ = cut_filled_prompt(prompt_of(model, "link"), PS2, note)
    assert squash("alpha content") in shown
    schema = next(request.response_schema for request in model.requests if request.step == "link")
    assert set(schema["properties"]) == {"suggested_connections"}


@pytest.mark.parametrize("content", ["plain content", "literal {keywords} and {context} stay"])
@pytest.mark.parametrize("names", [("alpha",), ("alpha", "beta", "gamma")])
def test_evolution_prompt_is_ps3_with_all_neighbors(content, names):
    # Appendix B.3 "Make decisions about its evolution.", Decided: one slot holds all neighbours
    from amem.language.prompts import evolution_prompt

    note = make_note("fresh", content=content)
    neighbors = [make_note(name) for name in names]
    keywords, shown, _ = cut_filled_prompt(evolution_prompt(note, neighbors), PS3, note)
    assert all(keyword in keywords for keyword in note.keywords)
    places = [shown.index(squash(neighbor.content)) for neighbor in neighbors]
    assert places == sorted(places)
    for neighbor in neighbors:
        parts = (neighbor.id, neighbor.context, *neighbor.keywords, *neighbor.tags)
        assert [part for part in parts if squash(part) not in shown] == []


def test_add_sends_the_evolution_prompt_and_asks_for_the_fields():
    # Appendix B.3 "Return your decision in JSON format"
    model = scripted_model()
    memory, _, _ = make_memory(model, [make_note("alpha")])
    note = memory.add("music", "noon")
    cut_filled_prompt(prompt_of(model, "evolution"), PS3, note)
    schema = next(request.response_schema for request in model.requests if request.step == "evolution")
    assert set(schema["properties"]) >= {
        "should_evolve",
        "actions",
        "suggested_connections",
        "tags_to_update",
        "new_context_neighborhood",
        "new_tags_neighborhood",
    }


def test_reply_in_the_printed_structure_is_read_field_by_field():
    # Appendix B.3 "Return your decision in JSON format with the following structure"
    from amem.language.replies import EvolutionDecision, parse_reply

    reply = {
        "should_evolve": True,
        "actions": ["strengthen", "merge", "prune"],
        "suggested_connections": ["id-alpha"],
        "tags_to_update": ["tag_1", "tag_n"],
        "new_context_neighborhood": ["new context", "other context"],
        "new_tags_neighborhood": [["tag_1"], ["tag_2", "tag_n"]],
    }
    parsed = parse_reply(json.dumps(reply), EvolutionDecision)
    assert {name: getattr(parsed, name) for name in reply} == reply
    assert parsed.new_keywords_neighborhood == []


@pytest.mark.parametrize(
    "text",
    ["", "strengthen", '{"should_evolve": true, "actions": ["stre', '[["new_memory"], ["neighbor_memory_1"]]'],
    ids=["empty", "prose", "cut-off", "list"],
)
def test_reply_outside_the_structure_is_refused(text):
    # Appendix B.3 "Return your decision in JSON format"
    from amem.language.replies import EvolutionDecision, parse_reply
    from amem.notes.errors import ModelReplyError

    with pytest.raises(ModelReplyError):
        parse_reply(text, EvolutionDecision)


def test_every_variant_sends_the_same_prompts():
    # §4.2 Implementation Details "employing identical system" prompts for every compared method
    prompts = {}
    for variant in ("full", "without_evolution", "without_links_and_evolution"):
        model = scripted_model()
        memory, _, _ = make_memory(model, [make_note("alpha")], variant=variant)
        memory.add("music", "noon")
        prompts[variant] = {request.step: request.prompt for request in model.requests}
    full = prompts["full"]
    assert set(full) == {"analysis", "link", "evolution"}
    assert prompts["without_evolution"] == {step: full[step] for step in ("analysis", "link")}
    assert prompts["without_links_and_evolution"] == {"analysis": full["analysis"]}


@pytest.mark.parametrize("fields", [NORA, EMIL], ids=["nora", "emil"])
def test_note_text_opens_with_time_and_content(fields):
    # Appendix B.4 "memory context: The main topic is the speaker", then the memory content
    from amem.language.prompts import render_note

    text = squash(render_note(make_note("x", **fields)))
    assert text.startswith(squash(f"talk start time:{fields['time']} memory content: {fields['content']}"))


@pytest.mark.parametrize(("fields", "lists"), [(NORA, NORA_LISTS), (EMIL, EMIL_LISTS)], ids=["nora", "emil"])
def test_note_text_ends_with_context_keywords_and_tags(fields, lists):
    # Appendix B.4 "memory context: The main topic is the speaker"
    # Method "memory context: The speaker discusses their creative process"
    from amem.language.prompts import render_note

    text = squash(render_note(make_note("x", **fields)))
    assert text.endswith(squash(f"{fields['content']} memory context: {fields['context']} {lists}"))


def test_answer_prompt_holds_the_notes_and_then_the_question():
    # Appendix B.4 Decided: the notes in the layout of Appendix B.4, then the question
    from amem.language.prompts import answer_prompt, render_note

    question = "Which hobby did Nora start in October 2023?"
    notes = [make_note("d", **NORA), make_note("c", **EMIL)]
    prompt = answer_prompt(question, notes)
    places = [prompt.index(render_note(note)) for note in notes]
    assert 0 < places[0] < places[1] < prompt.rindex(question)


def test_answer_is_the_text_of_the_json_reply():
    # Method Decided: the reply is JSON {"answer": text}
    model = scripted_model(answer="photography")
    memory, _, _ = make_memory(model, [make_note("d", **NORA)])
    answer = memory.answer("Which hobby? music", k=1)
    assert answer.text == "photography"
    assert "answer" in model.requests[-1].response_schema["properties"]


@pytest.mark.parametrize("text", ['{"answer": ""}', "{}", "photography"], ids=["blank", "no-field", "prose"])
def test_answer_reply_without_text_is_refused(text):
    # Method Decided: the reply is JSON {"answer": text}
    from amem.language.replies import AnswerReply, parse_reply
    from amem.notes.errors import ModelReplyError

    with pytest.raises(ModelReplyError):
        parse_reply(text, AnswerReply)
