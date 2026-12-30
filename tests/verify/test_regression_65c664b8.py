def test_requires_printed_decision_fields():
    import json
    import pytest
    from amem.language.replies import EvolutionDecision, parse_reply
    from amem.notes.errors import ModelReplyError

    with pytest.raises(ModelReplyError):
        parse_reply(json.dumps({"should_evolve": True}), EvolutionDecision)
