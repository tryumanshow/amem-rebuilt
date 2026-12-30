import sys
from types import SimpleNamespace

import numpy as np
import pytest

from amem.metrics.meteor import meteor
from amem.notes.errors import AmemError, EncoderError
from amem.providers.sentence_encoder import SentenceEncoder
from amem.providers.wordnet_lexicon import WordNetLexicon


class FakeTransformer:
    def __init__(self, name: str) -> None:
        self.loaded_name = name

    def encode(self, texts: list[str], **options: object) -> np.ndarray:
        if "fail" in texts:
            raise RuntimeError("out of memory")
        return np.asarray([[len(text), len(self.loaded_name)] for text in texts])


def test_paper_encoder_is_loaded_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_library = SimpleNamespace(SentenceTransformer=FakeTransformer)
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_library)
    encoder = SentenceEncoder()
    assert encoder.name == "all-MiniLM-L6-v2"
    np.testing.assert_array_equal(encoder.encode(["ab"])[0], [2, len("all-MiniLM-L6-v2")])
    with pytest.raises(EncoderError, match="out of memory"):
        encoder.encode(["fail"])


def test_missing_library_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    with pytest.raises(EncoderError, match="encoder"):
        SentenceEncoder()


def test_porter_stems_and_synonyms() -> None:
    synsets = {"car": [SimpleNamespace(lemma_names=lambda: ["Auto", "motor_car", "car"])]}
    lexicon = WordNetLexicon(wordnet=SimpleNamespace(synsets=lambda word: synsets.get(word, [])))
    assert lexicon.stem("running") == "run"
    assert lexicon.list_synonyms("car") == {"auto", "car"}
    assert meteor("autos running", "auto runs", lexicon) == pytest.approx(1 - 0.5 / 8)


def test_missing_wordnet_files_are_named(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("nltk.data.path", [])
    with pytest.raises(AmemError, match="python -m nltk"):
        WordNetLexicon()
