def test_official_query_falls_back_to_the_raw_reply():
    import json

    from amem import open_memory
    from amem.language.scripted import ScriptedModel, WordHashEncoder

    def reply(request):
        if request.step == "analysis":
            return json.dumps({"keywords": ["key"], "context": "said", "tags": ["talk"]})
        if request.step == "evolution":
            return json.dumps(
                {
                    "should_evolve": False,
                    "actions": [],
                    "suggested_connections": [],
                    "tags_to_update": [],
                    "new_context_neighborhood": [],
                    "new_tags_neighborhood": [],
                }
            )
        if request.step == "query":
            return " blue whale "
        return json.dumps({"answer": "an answer"})

    memory = open_memory(ScriptedModel(reply), WordHashEncoder(), fidelity="official")
    memory.add("red apple", "noon")
    memory.add("blue whale", "noon")
    hits = memory.retrieve("What is red?", k=1)
    assert hits[0].note.content == "blue whale"
