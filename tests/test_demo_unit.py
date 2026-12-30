import pytest

from amem.demo.conversation import main
from amem.demo.real_models import main as main_real
from amem.demo.real_models import run_with_scores
from amem.language.scripted import ScriptedModel, WordHashEncoder


def test_demo_links_evolves_and_answers(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    printed = capsys.readouterr().out
    assert "context: Nora's new hobby, which later won a prize.\n  linked with: ['3']" in printed
    assert "(through a link)" in printed
    assert "F1 against 'photography': 1.00" in printed


class _PlainLexicon:
    def stem(self, word: str) -> str:
        return word

    def list_synonyms(self, word: str) -> frozenset[str]:
        return frozenset()


def test_real_models_score_the_answer(capsys: pytest.CaptureFixture[str]) -> None:
    replies = {
        "analysis": '{"keywords": ["photo"], "context": "Nora.", "tags": ["hobby"]}',
        "link": '{"suggested_connections": []}',
        "evolution": '{"should_evolve": false}',
        "answer": '{"answer": "photography"}',
    }
    run_with_scores(ScriptedModel(lambda request: replies[request.step]), WordHashEncoder(), _PlainLexicon())
    printed = capsys.readouterr().out
    assert "METEOR: 0.50" in printed
    assert "SBERT similarity: 1.00" in printed


def test_prod_validation_real_models_need_a_name(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.argv", ["real_models"])
    with pytest.raises(SystemExit):
        main_real()
    assert "--model" in capsys.readouterr().err
