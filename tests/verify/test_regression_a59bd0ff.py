def test_official_add_survives_a_write_and_a_read_during_the_analysis():
    import json

    from amem import InMemoryNoteStore, open_memory
    from amem.language.scripted import ScriptedModel, WordHashEncoder

    no_change = {
        "should_evolve": False,
        "actions": [],
        "suggested_connections": [],
        "tags_to_update": [],
        "new_context_neighborhood": [],
        "new_tags_neighborhood": [],
    }

    def plain(request):
        if request.step == "analysis":
            return json.dumps({"keywords": ["key"], "context": "said", "tags": ["talk"]})
        return json.dumps(no_change)

    store = InMemoryNoteStore()
    other = open_memory(ScriptedModel(plain), WordHashEncoder(), store, fidelity="official")
    other.add("red apple", "noon")

    def interrupted(request):
        if request.step == "analysis" and len(other.notes) == 1:
            other.add("blue sky", "noon")
            assert len(memory.notes) == 2  # a reader of the same object sees the new note
        return plain(request)

    memory = open_memory(ScriptedModel(interrupted), WordHashEncoder(), store, fidelity="official")
    memory.add("red pear", "noon")
    assert [note.content for note in memory.notes] == ["red apple", "blue sky", "red pear"]
