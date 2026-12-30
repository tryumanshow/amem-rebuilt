def test_link_instruction_names_similar_contexts():
    import json

    from amem.language.scripted import ScriptedModel, WordHashEncoder
    from amem.memory.agentic_memory import AgenticMemory

    def reply(request):
        if request.step == "analysis":
            return json.dumps({"keywords": ["k1", "k2", "k3"], "context": "plain summary", "tags": ["t1", "t2", "t3"]})
        if request.step == "link":
            return json.dumps({"suggested_connections": []})
        return json.dumps({"should_evolve": False})

    model = ScriptedModel(reply)
    memory = AgenticMemory(model, WordHashEncoder())
    memory.add("old river", "day 1")
    memory.add("new river", "day 2")
    prompt = next(request.prompt for request in model.requests if request.step == "link")
    marker = "Consider its relationships with other memories."
    assert marker in prompt
    instruction = prompt.split(marker, 1)[1].lower()
    assert "attribute" in instruction
    # "by identifying shared attributes and similar contextual descriptions"
    assert "context" in instruction
