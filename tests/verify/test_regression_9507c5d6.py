def test_official_new_note_is_embedded_with_its_updated_tags():
    import json

    import numpy as np

    from amem import open_memory
    from amem.language.scripted import ScriptedModel

    class CountingEncoder:
        name = "counting"

        def encode(self, texts):
            return [np.array([1.0, text.count("mango"), text.count("oldtag")], dtype=np.float32) for text in texts]

    def reply(request):
        if request.step == "analysis":
            return json.dumps({"keywords": ["key"], "context": "said", "tags": ["oldtag"]})
        return json.dumps(
            {
                "should_evolve": True,
                "actions": ["strengthen"],
                "suggested_connections": [],
                "tags_to_update": ["mango"],
                "new_context_neighborhood": [],
                "new_tags_neighborhood": [],
            }
        )

    memory = open_memory(ScriptedModel(reply), CountingEncoder(), fidelity="official")
    memory.add("red apple", "noon")
    note = memory.notes[0]
    assert note.tags == ("mango",)
    # official add_note embeds after process_memory has replaced the tags
    assert note.embedding.tolist() == [1.0, 1.0, 0.0]
