def test_rejects_too_few_items_and_empty_context():
    import json
    import pytest
    from amem.language.replies import NoteAnalysis, parse_reply
    from amem.notes.errors import ModelReplyError

    for reply in (
        {"keywords": [], "context": "One sentence.", "tags": ["a", "b", "c"]},
        {"keywords": ["a", "b", "c"], "context": "One sentence.", "tags": []},
        {"keywords": ["a", "b", "c"], "context": "", "tags": ["x", "y", "z"]},
    ):
        with pytest.raises(ModelReplyError):
            parse_reply(json.dumps(reply), NoteAnalysis)
