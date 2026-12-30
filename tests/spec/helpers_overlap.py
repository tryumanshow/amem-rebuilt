"""A small scripted memory whose whole visible state can be compared as plain data."""

import json

GARDEN = "Caroline planted tomatoes in the garden."
SOIL = 'Caroline said: "garden soil needs compost"\nand 물 every day.'
CONCERT = "Melanie played violin at a concert."
ENTRIES = (
    (GARDEN, "2023-05-08 13:56"),
    (SOIL, "2023-05-09 10:00"),
    (CONCERT, "2023-06-01 20:30"),
)
ANALYSES = {
    GARDEN: {"keywords": ["garden", "tomatoes"], "context": "Planting a garden.", "tags": ["hobby"]},
    SOIL: {"keywords": ["soil", "compost"], "context": "Care of garden soil.", "tags": ["hobby", "정원"]},
    CONCERT: {"keywords": ["violin", "concert"], "context": "A concert.", "tags": ["music"]},
}
QUERIES = (("garden tomatoes", 1), ("violin concert", 2), ("compost", 10))
EVOLVED_CONTEXT = "Seen again in a later note."


def reply_text(request):
    """Link to the oldest note, evolve the nearest neighbour, answer with the prompt itself."""
    if request.step == "analysis":
        return json.dumps(next(reply for content, reply in ANALYSES.items() if content in request.prompt))
    if request.step == "link":
        return json.dumps({"suggested_connections": list(request.note_ids[:1])})
    if request.step == "evolution":
        return json.dumps(
            {
                "should_evolve": True,
                "actions": ["update_neighbor"],
                "suggested_connections": [],
                "tags_to_update": [],
                "new_context_neighborhood": [EVOLVED_CONTEXT],
                "new_tags_neighborhood": [["evolved", "hobby"]],
                "new_keywords_neighborhood": [["evolved", "garden"]],
            }
        )
    return json.dumps({"answer": request.prompt})


def open_memory(path):
    """Open the memory kept in a file with the scripted model and the word encoder."""
    from amem.language.scripted import ScriptedModel, WordHashEncoder
    from amem.memory.agentic_memory import AgenticMemory
    from amem.stores.sqlite_store import SqliteNoteStore

    return AgenticMemory(ScriptedModel(reply_text), WordHashEncoder(), SqliteNoteStore(path))


def fill_memory(path):
    """Build the memory of `ENTRIES` in a file."""
    memory = open_memory(path)
    for content, time in ENTRIES:
        memory.add(content, time)
    return memory


def describe_notes(memory):
    """Every field of every note, as JSON data."""
    return [
        {
            "id": note.id,
            "content": note.content,
            "time": note.time,
            "keywords": list(note.keywords),
            "tags": list(note.tags),
            "context": note.context,
            "embedding": [float(value) for value in note.embedding],
            "dtype": str(note.embedding.dtype),
            "links": list(note.links),
        }
        for note in memory.notes
    ]


def describe_results(memory):
    """What the memory gives for `QUERIES`; similarities are rounded to float32 noise."""
    results = []
    for query, k in QUERIES:
        hits = [[hit.note.id, round(hit.similarity, 5), hit.is_linked] for hit in memory.retrieve(query, k=k)]
        answer = memory.answer(query, k=k)
        results.append({"hits": hits, "answer": answer.text, "used": [hit.note.id for hit in answer.retrieved]})
    return results


def describe_memory(memory):
    """Notes and results together."""
    return {"notes": describe_notes(memory), "results": describe_results(memory)}
