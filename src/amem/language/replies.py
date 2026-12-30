"""The replies of the language model steps: their fields and how they are read."""

import re
from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError, model_validator

from amem.notes._checks import check_text
from amem.notes.errors import ModelReplyError

__all__ = [
    "AnswerReply",
    "EvolutionDecision",
    "LinkDecision",
    "NoteAnalysis",
    "StepReply",
    "parse_reply",
    "response_schema",
]


# The actions that Appendix B.3 names; it does not say what `merge` and `prune` do.
KNOWN_ACTIONS: tuple[str, ...] = ("strengthen", "update_neighbor", "merge", "prune")

# The fields of Appendix B.3 beside `should_evolve`.
_PRINTED_FIELDS: tuple[str, ...] = (
    "actions",
    "suggested_connections",
    "tags_to_update",
    "new_context_neighborhood",
    "new_tags_neighborhood",
)

_CODE_FENCE = re.compile(r"```(?:json)?\s*\n(.*)\n?```", re.DOTALL | re.IGNORECASE)


def _refuse_blank(text: str) -> str:
    """Accept text with a visible character."""
    if not text.strip():
        raise ValueError("must not be blank")
    return text


def _refuse_unknown(action: str) -> str:
    """Accept an action the prompt names."""
    # Our choice: an action that the prompt does not name is an error, because the reply may be wrong elsewhere too.
    if action not in KNOWN_ACTIONS:
        raise ValueError(f"must be one of {', '.join(KNOWN_ACTIONS)}, not {action!r}")
    return action


# A keyword, a tag or a sentence.
_Words = Annotated[str, AfterValidator(_refuse_blank)]
_Action = Annotated[str, AfterValidator(_refuse_unknown)]
# Ids are numbers written as text, so a bare number is the same id.
_NoteId = Annotated[str, Field(coerce_numbers_to_str=True)]


class StepReply(BaseModel):
    """A reply; fields it does not name are ignored."""

    model_config = ConfigDict(extra="ignore", frozen=True)


# Our choice: an empty part is an error, because nothing could be found by it. Fewer than the three keywords and tags
# of the prompt are accepted, because a short remark may not hold three.
class NoteAnalysis(StepReply):
    """Reply of note construction (Appendix B.1). An empty part is an error, because nothing could be found by it.

    The prompt asks for at least three keywords and tags. Fewer are accepted, since a short remark may not hold three.

    Attributes:
        keywords: Keywords, most important first.
        context: One sentence of context.
        tags: Broad categories.
    """

    keywords: Annotated[list[_Words], Field(min_length=1)]
    context: _Words
    tags: Annotated[list[_Words], Field(min_length=1)]


class LinkDecision(StepReply):
    """Reply of link generation.

    Attributes:
        suggested_connections: Ids of the neighbors to link the new note with.
    """

    suggested_connections: list[_NoteId]


class EvolutionDecision(StepReply):
    """Reply of memory evolution (Appendix B.3). A decision to evolve needs every field that the paper prints.

    Attributes:
        should_evolve: Whether anything changes at all.
        actions: `strengthen` and `update_neighbor` have an effect; one that the prompt does not name is an error.
        suggested_connections: Ids of neighbors to link the new note with.
        tags_to_update: The updated tags of the new note.
        new_context_neighborhood: New context per neighbor; an empty one keeps the present context.
        new_tags_neighborhood: New tags per neighbor; an empty list keeps the present tags.
        new_keywords_neighborhood: New keywords per neighbor; an empty list keeps the present keywords.
    """

    should_evolve: bool
    actions: list[_Action] = Field(default_factory=list)
    suggested_connections: list[_NoteId] = Field(default_factory=list)
    tags_to_update: list[_Words] = Field(default_factory=list)
    new_context_neighborhood: list[str] = Field(default_factory=list)
    new_tags_neighborhood: list[list[_Words]] = Field(default_factory=list)
    new_keywords_neighborhood: list[list[_Words]] = Field(default_factory=list)

    @model_validator(mode="after")
    def _require_printed_fields(self) -> Self:
        """Refuse a decision to evolve that lacks a printed field; without evolution, none of them has an effect."""
        missing = [name for name in _PRINTED_FIELDS if name not in self.model_fields_set]
        # Our choice: a missing field is an error, because leaving it out could be a mistake or mean "no change".
        if self.should_evolve and missing:
            raise ValueError(f"{', '.join(missing)} must be given if should_evolve is true")
        return self


class AnswerReply(StepReply):
    """Reply to a question.

    Attributes:
        answer: The answer, not blank; a bare number is read as text.
    """

    answer: Annotated[str, Field(coerce_numbers_to_str=True), AfterValidator(_refuse_blank)]


def parse_reply[ReplyT: StepReply](reply_text: str, reply_type: type[ReplyT]) -> ReplyT:
    """Read the JSON text of a reply; a surrounding code fence is allowed.

    Args:
        reply_text: The text of the model.
        reply_type: The expected reply.

    Returns:
        The checked reply.

    Raises:
        ModelReplyError: If the text is not JSON or a field is missing or of the wrong type.
    """
    check_text("reply_text", reply_text)
    if not (isinstance(reply_type, type) and issubclass(reply_type, StepReply)):
        raise TypeError("reply_type must be a kind of StepReply")
    fenced = _CODE_FENCE.fullmatch(reply_text.strip())
    json_text = fenced.group(1) if fenced else reply_text
    if not json_text.strip():
        raise ModelReplyError(f"empty reply where {reply_type.__name__} was asked")
    try:
        return reply_type.model_validate_json(json_text)
    except ValidationError as error:
        problems = "; ".join(f"{'.'.join(map(str, e['loc'])) or 'reply'}: {e['msg']}" for e in error.errors())
        raise ModelReplyError(f"reply is not a valid {reply_type.__name__}: {problems}") from error


def response_schema(reply_type: type[StepReply]) -> dict[str, object]:
    """JSON schema of a reply in the strict form that structured output services ask for.

    Args:
        reply_type: The reply.

    Returns:
        A schema that requires every field and allows no other.
    """
    if not (isinstance(reply_type, type) and issubclass(reply_type, StepReply)):
        raise TypeError("reply_type must be a kind of StepReply")
    properties = {
        field_name: {key: part for key, part in field_schema.items() if key in ("type", "items")}
        for field_name, field_schema in reply_type.model_json_schema()["properties"].items()
    }
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }
