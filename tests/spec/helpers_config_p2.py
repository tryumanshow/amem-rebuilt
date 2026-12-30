"""Table 8 as printed, and a memory of unrelated notes answered by a script."""

import json

CATEGORIES = ("multi_hop", "temporal", "open_domain", "single_hop", "adversarial")

# Table 8, one row per model, columns in the order of CATEGORIES.
TABLE_8 = {
    "GPT-4o-mini": (40, 40, 50, 50, 40),
    "GPT-4o": (40, 40, 50, 50, 40),
    "Qwen2.5-1.5b": (10, 10, 10, 10, 10),
    "Qwen2.5-3b": (10, 10, 50, 10, 10),
    "Llama3.2-1b": (10, 10, 10, 10, 10),
    "Llama3.2-3b": (10, 20, 10, 10, 10),
}

CELLS = [(model, category, k) for model, row in TABLE_8.items() for category, k in zip(CATEGORIES, row, strict=True)]

REPLIES = {
    "analysis": {"keywords": ["entry"], "context": "An entry of a diary.", "tags": ["diary"]},
    "link": {"suggested_connections": []},
    "evolution": {
        "should_evolve": False,
        "actions": [],
        "suggested_connections": [],
        "tags_to_update": [],
        "new_context_neighborhood": [],
        "new_tags_neighborhood": [],
        "new_keywords_neighborhood": [],
    },
    "answer": {"answer": "photography"},
}


def build_memory(note_count):
    """Return a memory holding note_count notes without any link between them."""
    from amem.language.scripted import ScriptedModel, WordHashEncoder
    from amem.memory.agentic_memory import AgenticMemory

    model = ScriptedModel(lambda request: json.dumps(REPLIES[request.step]))
    memory = AgenticMemory(model, WordHashEncoder())
    for number in range(note_count):
        memory.add(f"diary entry number{number}", "4:40 pm on 3 May, 2023")
    return memory
