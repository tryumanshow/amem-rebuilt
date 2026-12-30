import json
from typing import Any

import numpy as np
import pytest

from amem.language.contracts import ModelRequest
from amem.language.prompts import analysis_prompt, answer_prompt, evolution_prompt, link_prompt
from amem.language.replies import (
    AnswerReply,
    EvolutionDecision,
    LinkDecision,
    NoteAnalysis,
    parse_reply,
    response_schema,
)
from amem.notes.errors import ModelReplyError
from amem.notes.note import Note


def make_note(note_id: str, content: str) -> Note:
    return Note(note_id, content, "1 May", ("k",), ("g",), "about", np.ones(2, dtype=np.float32))


def test_braces_in_content_stay_as_they_are() -> None:
    note = make_note("3", "use {keywords} and {0} }}")
    for prompt in (link_prompt(note, [make_note("1", "{x}")]), evolution_prompt(note, [make_note("1", "{x}")])):
        assert "use {keywords} and {0} }}" in prompt
        assert "memory id: 1\ntalk start time:1 May\nmemory content: {x}\n" in prompt


def test_neighbors_keep_their_order() -> None:
    prompt = evolution_prompt(make_note("3", "c"), [make_note("2", "near"), make_note("1", "far")])
    assert prompt.index("memory id: 2") < prompt.index("memory id: 1")


def test_analysis_and_answer_prompts() -> None:
    assert analysis_prompt("hi", "noon").endswith("talk start time:noon\nmemory content: hi")
    shown = answer_prompt("who?", [make_note("1", "hello")])
    assert "talk start time:1 May\nmemory content: hello\nmemory context: about\nmemory keywords: ['k']" in shown
    assert "who?" in shown
    assert "(none)" in answer_prompt("who?", [])


def test_fenced_reply_and_numeric_ids() -> None:
    reply = parse_reply('```json\n{"suggested_connections": [2, "3"]}\n```', LinkDecision)
    assert reply.suggested_connections == ["2", "3"]


@pytest.mark.parametrize("reply_text", ["", "  ", "no", "[]", '{"keywords": ["a"]}', '{"keywords": "a", "context": 1}'])
def test_unusable_reply_is_an_error(reply_text: str) -> None:
    with pytest.raises(ModelReplyError):
        parse_reply(reply_text, NoteAnalysis)


def test_empty_answer_is_an_error() -> None:
    assert parse_reply('{"answer": "7 May"}', AnswerReply).answer == "7 May"
    with pytest.raises(ModelReplyError, match="answer"):
        parse_reply('{"answer": ""}', AnswerReply)


def test_schema_is_strict() -> None:
    schema = response_schema(EvolutionDecision)
    assert schema["additionalProperties"] is False
    assert schema["required"] == list(EvolutionDecision.model_fields)
    assert schema["properties"]["new_tags_neighborhood"] == {  # type: ignore[index]
        "type": "array",
        "items": {"type": "array", "items": {"type": "string"}},
    }


@pytest.mark.parametrize("empty_part", [{"keywords": []}, {"tags": [" "]}, {"context": " "}])
def test_empty_part_of_an_analysis_is_an_error(empty_part: dict[str, Any]) -> None:
    analysis = {"keywords": ["photography"], "context": "Nora has a hobby.", "tags": ["hobby"]}
    assert parse_reply(json.dumps(analysis), NoteAnalysis).keywords == ["photography"]
    with pytest.raises(ModelReplyError, match=next(iter(empty_part))):
        parse_reply(json.dumps({**analysis, **empty_part}), NoteAnalysis)


@pytest.mark.parametrize(
    "missing",
    ["actions", "suggested_connections", "tags_to_update", "new_context_neighborhood", "new_tags_neighborhood"],
)
def test_decision_to_evolve_needs_every_printed_field(missing: str) -> None:
    whole: dict[str, Any] = {"should_evolve": True, "actions": [], "suggested_connections": [], "tags_to_update": []}
    whole |= {"new_context_neighborhood": [], "new_tags_neighborhood": []}
    assert parse_reply(json.dumps(whole), EvolutionDecision).should_evolve
    del whole[missing]
    with pytest.raises(ModelReplyError, match=f"{missing} must be given"):
        parse_reply(json.dumps(whole), EvolutionDecision)
    assert not parse_reply(json.dumps(whole | {"should_evolve": False}), EvolutionDecision).should_evolve


def test_blank_answer_is_an_error() -> None:
    with pytest.raises(ModelReplyError, match="answer"):
        parse_reply('{"answer": " \\n"}', AnswerReply)


@pytest.mark.parametrize(
    "wrong_part", [{"keywords": ["a", " "]}, {"tags": ["", "b"]}, {"keywords": ["a", 7]}, {"context": 7}]
)
def test_blank_words_and_numbers_in_an_analysis_are_an_error(wrong_part: dict[str, Any]) -> None:
    analysis = {"keywords": ["photography"], "context": "Nora has a hobby.", "tags": ["hobby"]}
    with pytest.raises(ModelReplyError, match=next(iter(wrong_part))):
        parse_reply(json.dumps({**analysis, **wrong_part}), NoteAnalysis)


@pytest.mark.parametrize(
    "wrong_part",
    [
        {"actions": ["delete"]},
        {"actions": [1]},
        {"tags_to_update": ["a", " "]},
        {"new_context_neighborhood": [5]},
        {"new_tags_neighborhood": [["a", ""]]},
        {"new_keywords_neighborhood": [[3]]},
    ],
)
def test_wrong_part_of_an_evolution_is_an_error(wrong_part: dict[str, Any]) -> None:
    with pytest.raises(ModelReplyError, match=next(iter(wrong_part))):
        parse_reply(json.dumps({"should_evolve": True, "actions": [], **wrong_part}), EvolutionDecision)


def test_usable_evolution_is_read_as_before() -> None:
    reply = {
        "should_evolve": True,
        "actions": ["strengthen", "update_neighbor", "merge", "prune"],
        "suggested_connections": [1, "2"],
        "tags_to_update": [],
        "new_context_neighborhood": ["", "about"],
        "new_tags_neighborhood": [[], ["a"]],
    }
    decision = parse_reply(json.dumps(reply), EvolutionDecision)
    assert decision.actions == reply["actions"]
    assert decision.suggested_connections == ["1", "2"]
    assert decision.new_context_neighborhood == ["", "about"]
    assert decision.new_tags_neighborhood == [[], ["a"]]


@pytest.mark.parametrize("wrong", [[], "", [("type", "object")]])
def test_prod_validation_response_schema_must_be_a_mapping(wrong: Any) -> None:
    with pytest.raises(TypeError, match="response_schema"):
        ModelRequest("analysis", "A prompt.", (), wrong)
