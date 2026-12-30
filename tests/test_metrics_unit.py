import math
from collections.abc import Sequence

import numpy as np
import pytest

from amem.language.scripted import WordHashEncoder
from amem.metrics.meteor import meteor
from amem.metrics.overlap import bleu_1, corpus_bleu_1, f1_score, rouge_2, rouge_l
from amem.metrics.semantic import sbert_similarity
from amem.notes.errors import EncoderError


class SmallLexicon:
    def stem(self, word: str) -> str:
        return word.removesuffix("s")

    def list_synonyms(self, word: str) -> frozenset[str]:
        return frozenset({"car": {"auto"}}.get(word, set()))


class ShortEncoder:
    name = "short"

    def encode(self, texts: object) -> list[np.ndarray]:
        return [np.ones(3)]


def test_hand_computed_scores() -> None:
    prediction, reference = "The cat, the cat!", "the cat sat on the mat"
    assert f1_score(prediction, reference) == pytest.approx(2 * (3 / 4) * (3 / 6) / (3 / 4 + 3 / 6))
    assert bleu_1(prediction, reference) == pytest.approx(3 / 4 * math.exp(1 - 6 / 4))
    assert rouge_l(prediction, reference) == pytest.approx(2 * (3 / 6) * (3 / 4) / (3 / 6 + 3 / 4))
    assert rouge_2(prediction, reference) == pytest.approx(1 / 5)
    assert rouge_l("a", "a b", beta=2.0) == pytest.approx(5 * 0.5 / (0.5 + 4))


def test_empty_texts_score_zero() -> None:
    for score in (f1_score, bleu_1, rouge_l, rouge_2):
        assert score("", "word") == score("word", "") == score("", "") == 0.0


def test_several_references() -> None:
    assert bleu_1("a a b", ["a", "a a c d"]) == pytest.approx(2 / 3 * math.exp(1 - 4 / 3))


def test_chunks_and_f_mean() -> None:
    assert meteor("the cat", "the cat", SmallLexicon()) == pytest.approx(1 - 0.5 * (1 / 2) ** 3)
    assert meteor("the dog the cat", "the cat the dog", SmallLexicon()) == pytest.approx(1 - 0.5 * (2 / 4) ** 3)
    assert meteor("cat", "a cat", SmallLexicon()) == pytest.approx(10 * 0.5 / (0.5 + 9) * 0.5)


def test_first_words_apart_are_two_chunks() -> None:
    assert meteor("b x", "x a b", SmallLexicon()) == pytest.approx(10 * (2 / 3) / (2 / 3 + 9) * 0.5)


def test_stems_and_synonyms_count() -> None:
    assert meteor("cats", "cat", SmallLexicon()) == pytest.approx(0.5)
    assert meteor("auto", "car", SmallLexicon()) == pytest.approx(0.5)
    assert meteor("bus", "car", SmallLexicon()) == 0.0


def test_similarity_of_words() -> None:
    assert sbert_similarity("a b", "b a", WordHashEncoder()) == pytest.approx(1.0)
    assert sbert_similarity("alpha", "beta", WordHashEncoder()) == pytest.approx(0.0)
    with pytest.raises(EncoderError):
        sbert_similarity("a", "b", ShortEncoder())  # type: ignore[arg-type]


def test_prod_validation_scores() -> None:
    with pytest.raises(TypeError, match="prediction"):
        f1_score(None, "x")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="references"):
        bleu_1("x", [])
    with pytest.raises(ValueError, match="beta"):
        rouge_l("x", "x", beta=float("nan"))


def test_failing_encoder_is_an_encoder_error() -> None:
    class FailingEncoder:
        name = "failing"

        def encode(self, texts: Sequence[str]) -> list[list[float]]:
            raise OSError("disk")

    with pytest.raises(EncoderError, match="disk"):
        sbert_similarity("one", "two", FailingEncoder())


def test_corpus_sums_before_it_divides() -> None:
    # 1 of 1 and 1 of 3 words match: 2 of 4, both texts as long as their references.
    assert corpus_bleu_1(["a", "a b c"], ["a", ["a x y"]]) == pytest.approx(0.5)
    assert corpus_bleu_1(["a b"], [["a b", "c"]]) == bleu_1("a b", ["a b", "c"]) == 1.0
    assert corpus_bleu_1(["a", ""], ["a", "b"]) == pytest.approx(math.exp(-1))
    with pytest.raises(ValueError, match="references"):
        corpus_bleu_1(["a"], [])
    with pytest.raises(ValueError, match="predictions"):
        corpus_bleu_1([], [])


def test_prod_validation_beta_with_an_infinite_square() -> None:
    with pytest.raises(ValueError, match="beta"):
        rouge_l("a", "a b", beta=1e200)


def test_synonym_stage_aligns_as_many_words_as_possible() -> None:
    class Table(SmallLexicon):
        def list_synonyms(self, word: str) -> frozenset[str]:
            return frozenset({"joyful": {"happy", "cheerful"}, "glad": {"happy"}}.get(word, ()))

    # joyful with cheerful and glad with happy: two matches in two chunks.
    assert meteor("joyful glad", "happy cheerful", Table()) == pytest.approx(0.5)
