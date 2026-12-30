"""The prompts of the method: the templates of Appendix B and how notes are written into them."""

from collections.abc import Sequence

from amem.notes._checks import check_text
from amem.notes.note import Note

__all__ = [
    "ANSWER_PROMPT",
    "EVOLUTION_KEYWORDS_INSTRUCTION",
    "LINK_GENERATION_PROMPT",
    "LINK_REPLY_INSTRUCTION",
    "MEMORY_EVOLUTION_PROMPT",
    "NOTE_CONSTRUCTION_PROMPT",
    "analysis_prompt",
    "answer_prompt",
    "evolution_prompt",
    "link_prompt",
    "render_note",
]

# Paper Appendix B.1, the template P_s1.
NOTE_CONSTRUCTION_PROMPT: str = """Generate a structured analysis of the following content by:
1. Identifying the most salient keywords (focus on nouns, verbs, and key concepts)
2. Extracting core themes and contextual elements
3. Creating relevant categorical tags
Format the response as a JSON object:
{
"keywords": [
// several specific, distinct keywords that capture key concepts and terminology
// Order from most to least important
// Don't include keywords that are the name of the speaker or time
// At least three keywords, but don't be too redundant.
],
"context":
// one sentence summarizing:
// - Main topic/domain
// - Key arguments/points
// - Intended audience/purpose
,
"tags": [
// several broad categories/themes for classification
// Include domain, format, and type tags
// At least three tags, but don't be too redundant.
]
}
Content for analysis:"""

# Paper Appendix B.2, the template P_s2.
LINK_GENERATION_PROMPT: str = """\
You are an AI memory evolution agent responsible for managing and evolving a knowledge base.
Analyze the the new memory note according to keywords and context, also with their several nearest neighbors memory.
The new memory context:
{context} content: {content}
keywords: {keywords}
The nearest neighbors memories: {nearest_neighbors_memories}
Based on this information, determine:
Should this memory be evolved? Consider its relationships with other memories."""

# Our choice: a reply format for links. The printed template names none, while §3.2 needs the links of the new note.
LINK_REPLY_INSTRUCTION: str = """Decide which of the nearest neighbors memories the new memory should be connected to, \
based on their common attributes and similar contextual descriptions.
Return JSON: {"suggested_connections": ["memory id", ...]}. Use only the memory ids shown above; \
return an empty list if no connection is meaningful."""

# Paper Appendix B.3, the template P_s3; doubled braces print as single ones.
MEMORY_EVOLUTION_PROMPT: str = """\
You are an AI memory evolution agent responsible for managing and evolving a knowledge base.
Analyze the the new memory note according to keywords and context, also with their several nearest neighbors memory.
Make decisions about its evolution.
The new memory context:{context}
content: {content}
keywords: {keywords}
The nearest neighbors memories:{nearest_neighbors_memories}
Based on this information, determine:
1. What specific actions should be taken (strengthen, update_neighbor)?
1.1 If choose to strengthen the connection, which memory should it be connected to? \
Can you give the updated tags of this memory?
1.2 If choose to update neighbor, you can update the context and tags of these memories \
based on the understanding of these memories.
Tags should be determined by the content of these characteristic of these memories, \
which can be used to retrieve them later and categorize them.
All the above information should be returned in a list format according to the sequence: \
[[new_memory],[neighbor_memory_1],
...[neighbor_memory_n]]
These actions can be combined.
Return your decision in JSON format with the following structure: {{
"should_evolve": true/false,
"actions": ["strengthen", "merge", "prune"],
"suggested_connections": ["neighbor_memory_ids"],
"tags_to_update": ["tag_1",..."tag_n"],
"new_context_neighborhood": ["new context",...,"new context"],
"new_tags_neighborhood": [["tag_1",...,"tag_n"],...["tag_1",...,"tag_n"]],
}}"""

# Our choice: a field for new keywords. §3.3 also evolves keywords, for which the printed structure has none.
EVOLUTION_KEYWORDS_INSTRUCTION: str = """Also return "new_keywords_neighborhood": \
[["keyword_1",...,"keyword_n"],...["keyword_1",...,"keyword_n"]].
Every neighborhood list has one entry per neighbor memory, in the order shown above; \
repeat the present entry of a memory that should stay as it is, and give no entry for the new memory. \
To update neighbors, include "update_neighbor" in "actions"."""

# Our choice: our own prompt for the answer. The paper prints the layout of the retrieved memories, but no
# instruction.
ANSWER_PROMPT: str = """Answer the question from the memories of earlier conversations below.
Give a short phrase, with the exact words of the memories where possible. \
Work out dates from the talk start time. \
If the memories do not contain the answer, say that it is not mentioned.
Return JSON: {{"answer": "..."}}

Memories:
{memories}

Question: {question}"""


def render_note(note: Note) -> str:
    """Write a note in the layout of Appendix B.4.

    Args:
        note: The note.

    Returns:
        Five lines: talk start time, memory content, memory context, memory keywords and memory tags.
    """
    if not isinstance(note, Note):
        raise TypeError(f"note must be a Note, not {type(note).__name__}")
    return (
        f"talk start time:{note.time}\n"
        f"memory content: {note.content}\n"
        f"memory context: {note.context}\n"
        f"memory keywords: {list(note.keywords)}\n"
        f"memory tags: {list(note.tags)}"
    )


def _check_notes(argument_name: str, notes: Sequence[Note]) -> Sequence[Note]:
    """Accept a sequence of notes."""
    if not isinstance(notes, Sequence) or not all(isinstance(note, Note) for note in notes):
        raise TypeError(f"{argument_name} must be a sequence of Note")
    return notes


def _fill_template(template: str, note: Note, neighbors: Sequence[Note]) -> str:
    """Put the new note and its neighbors, each with its id, into a template of Appendix B."""
    if not isinstance(note, Note):
        raise TypeError(f"note must be a Note, not {type(note).__name__}")
    shown = [f"memory id: {neighbor.id}\n{render_note(neighbor)}" for neighbor in _check_notes("neighbors", neighbors)]
    return template.format(
        context=note.context,
        content=note.content,
        keywords=list(note.keywords),
        nearest_neighbors_memories="\n" + "\n\n".join(shown),
    )


def analysis_prompt(content: str, time: str) -> str:
    """The prompt of note construction (Eq. 2).

    Args:
        content: The interaction.
        time: When it took place.

    Returns:
        The template P_s1 followed by the time and the content.
    """
    check_text("content", content)
    check_text("time", time)
    return f"{NOTE_CONSTRUCTION_PROMPT}\ntalk start time:{time}\nmemory content: {content}"


def link_prompt(note: Note, neighbors: Sequence[Note]) -> str:
    """The prompt of link generation (Eq. 6).

    Args:
        note: The new note.
        neighbors: Its nearest existing notes, most similar first.

    Returns:
        The template P_s2 filled in, followed by the form of the reply.
    """
    return f"{_fill_template(LINK_GENERATION_PROMPT, note, neighbors)}\n{LINK_REPLY_INSTRUCTION}"


def evolution_prompt(note: Note, neighbors: Sequence[Note]) -> str:
    """The prompt of memory evolution (Eq. 7), one for all neighbors.

    Args:
        note: The new note.
        neighbors: Its nearest existing notes, most similar first.

    Returns:
        The template P_s3 filled in, followed by the field for keywords.
    """
    return f"{_fill_template(MEMORY_EVOLUTION_PROMPT, note, neighbors)}\n{EVOLUTION_KEYWORDS_INSTRUCTION}"


def answer_prompt(question: str, notes: Sequence[Note]) -> str:
    """The prompt that answers a question from retrieved notes (§3.4).

    Args:
        question: The question.
        notes: The retrieved notes, in the order in which they are shown.

    Returns:
        Instruction, notes and question.
    """
    check_text("question", question)
    memories = "\n\n".join(render_note(note) for note in _check_notes("notes", notes))
    return ANSWER_PROMPT.format(memories=memories or "(none)", question=question)
