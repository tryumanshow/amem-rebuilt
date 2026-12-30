import json
import subprocess
import sys
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).parent.parent


def make_analysis(word: str) -> dict[str, object]:
    return {"keywords": [word], "context": f"on {word}", "tags": ["talk"]}


TURNS = [
    {"content": "red apple", "time": "t1", "analysis": make_analysis("apple")},
    {"content": "blue sky", "time": "t2", "analysis": make_analysis("sky")},
    {"content": "red pear", "time": "t3", "analysis": make_analysis("pear"), "link": {"positions": [1]}},
]
CASES = {
    "rank": {"kind": "rank", "query": [1, 0], "vectors": [[0, 1], [1, 1], [2, 0]], "k": 2},
    "f1": {"kind": "f1", "pairs": [["a b", "a"], ["x", "y"]]},
    "k": {"kind": "k of table 8", "model": "Llama3.2-3b", "categories": ["temporal", "multi_hop"]},
    "memory": {"kind": "memory", "turns": TURNS, "queries": [{"text": "pear", "k": 1}, {"text": "apple", "k": 1}]},
    "talk": {
        "kind": "conversation",
        "turns": TURNS,
        "questions": [{"text": "the sky?", "category": "temporal", "k": 1}],
    },
    "wrong": {"kind": "nothing"},
}


def test_every_kind_of_case(tmp_path: Path) -> None:
    cases, out = tmp_path / "cases", tmp_path / "out"
    cases.mkdir()
    for name, case in CASES.items():
        (cases / f"{name}.json").write_text(json.dumps(case))
    command = [sys.executable, str(REPOSITORY / "tools" / "answer_cases.py"), str(cases), str(out)]
    command += ["--model", str(REPOSITORY / "tests" / "case_helper.py")]
    finished = subprocess.run(command, capture_output=True, text=True, check=False)
    assert finished.returncode == 1
    assert "1 cases failed: wrong.json" in finished.stdout
    answers = {path.stem: json.loads(path.read_text()) for path in out.glob("*.json")}
    assert [hit["position"] for hit in answers["rank"]] == [2, 1]
    assert answers["rank"][1]["similarity"] == pytest.approx(0.5**0.5)
    assert answers["f1"] == pytest.approx([2 / 3, 0])
    assert answers["k"] == {"temporal": 20, "multi_hop": 10}
    assert answers["memory"]["links"] == [[1, 2]]
    assert answers["memory"]["found"] == [[1, 2], [0]]
    assert answers["memory"]["notes"][0] == {"content": "red apple", "time": "t1", **make_analysis("apple")}
    assert answers["talk"] == {"answers": ["blue sky"]}
