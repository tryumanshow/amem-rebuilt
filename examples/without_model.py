"""Two memories that are linked, without a model: scripted replies take its place."""

import json

from amem import AgenticMemory
from amem.language.scripted import ScriptedModel, WordHashEncoder

REPLIES = {
    "analysis": {"keywords": ["photography"], "context": "Nora has a new hobby.", "tags": ["hobby"]},
    "link": {"suggested_connections": ["1"]},
    "evolution": {"should_evolve": False},
    "answer": {"answer": "photography"},
}

memory = AgenticMemory(ScriptedModel(lambda request: json.dumps(REPLIES[request.step])), WordHashEncoder())
memory.add("Nora says: I have started taking photos.", time="3 October, 2023")
memory.add("Nora says: One of my photos won a prize!", time="14 November, 2023")
print(memory.notes[0].links)
print(memory.answer("Which hobby did Nora start?", k=1).text)
