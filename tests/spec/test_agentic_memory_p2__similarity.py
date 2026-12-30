"""Spec of the SBERT similarity and of the cosine it is defined by."""

import math

import numpy as np
import pytest
from helpers_agentic_memory_p2 import TableEncoder
from hypothesis import given
from hypothesis import strategies as st

COORDINATE = st.integers(-50, 50)
PAIRS = st.integers(1, 8).flatmap(
    lambda size: st.tuples(*[st.lists(COORDINATE, min_size=size, max_size=size).filter(any) for _ in range(2)])
)


def expected_cosine(left, right):
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    return dot / (math.hypot(*left) * math.hypot(*right))


@pytest.mark.parametrize(
    ("left", "right", "value"),
    [
        ([1, 0], [5, 0], 1.0),
        ([1, 0], [0, 3], 0.0),
        ([1, 2], [-2, -4], -1.0),
        ([3, 4], [4, 3], 24 / 25),
        ([2], [7], 1.0),
        ([0, 0], [1, 2], 0.0),
        ([0, 0], [0, 0], 0.0),
    ],
)
def test_values_worked_out_by_hand(left, right, value):
    """Appendix A.2 Evaluation Metric "measures the semantic similarity". Eq. 25 "a⋅b cos(a, b)"; 0 for length zero."""
    from amem.metrics.semantic import sbert_similarity
    from amem.notes.similarity import cosine_similarity

    assert cosine_similarity(left, right) == pytest.approx(value, abs=1e-6)
    encoder = TableEncoder({"said": left, "meant": right})
    assert sbert_similarity("said", "meant", encoder) == pytest.approx(value, abs=1e-6)


def test_the_encoder_is_the_argument():
    """Appendix A.2 Evaluation Metric Decided: the encoder is an argument, so another one gives another score."""
    from amem.metrics.semantic import sbert_similarity

    alike = TableEncoder({"a": [1, 1], "b": [1, 1]})
    apart = TableEncoder({"a": [1, 0], "b": [0, 1]})
    assert sbert_similarity("a", "b", alike) == pytest.approx(1)
    assert sbert_similarity("a", "b", apart) == pytest.approx(0)


@pytest.mark.parametrize("vector", [None, [math.nan, 1.0]])
def test_unusable_vectors_are_an_error(vector):
    """Appendix A.2 Evaluation Metric "two texts using sentence embeddings": no vector at all, or not a number."""
    from amem.metrics.semantic import sbert_similarity
    from amem.notes.errors import EncoderError

    class BrokenEncoder:
        name = "broken"

        def encode(self, texts):
            return [] if vector is None else [np.array(vector) for _ in texts]

    with pytest.raises(EncoderError):
        sbert_similarity("a", "b", BrokenEncoder())


@given(PAIRS)
def test_score_is_the_cosine_of_the_two_embeddings(pair):
    r"""Eq. 24 "SBERT_Similarity = cos(SBERT(x), SBERT(y))"."""
    from amem.metrics.semantic import sbert_similarity

    encoder = TableEncoder({"x": pair[0], "y": pair[1]})
    score = sbert_similarity("x", "y", encoder)
    assert score == pytest.approx(expected_cosine(*pair), abs=1e-5)


@given(PAIRS, st.integers(1, 20))
def test_cosine_formula_symmetry_scale_and_range(pair, factor):
    """Eq. 25 "a⋅b cos(a, b)" divided by both lengths."""
    from amem.notes.similarity import cosine_similarity

    left, right = pair
    value = cosine_similarity(left, right)
    assert value == pytest.approx(expected_cosine(left, right), abs=1e-5)
    assert value == pytest.approx(cosine_similarity(right, left), abs=1e-6)
    assert value == pytest.approx(cosine_similarity([factor * a for a in left], right), abs=1e-5)
    assert -value == pytest.approx(cosine_similarity([-a for a in left], right), abs=1e-6)
    assert abs(value) <= 1 + 1e-6


def test_vectors_of_two_sizes_are_refused():
    """Eq. 25 "a⋅b cos(a, b)" needs one dimension for both."""
    from amem.notes.similarity import cosine_similarity

    with pytest.raises((ValueError, TypeError)):
        cosine_similarity([1.0, 2.0], [1.0, 2.0, 3.0])


@given(st.text(min_size=1), st.text(min_size=1))
def test_the_whole_text_is_embedded(prediction, reference):
    """Eq. 25 "represents the sentence embedding of text": the text as given, not its words."""
    from amem.metrics.semantic import sbert_similarity

    table = {text: [len(text), sum(map(ord, text)) % 7, 1] for text in (prediction, reference)}
    encoder = TableEncoder(table)
    score = sbert_similarity(prediction, reference, encoder)
    assert set(encoder.seen) == {prediction, reference}
    expected = expected_cosine(table[prediction], table[reference])
    assert score == pytest.approx(expected, abs=1e-5)
    assert sbert_similarity(prediction, prediction, encoder) == pytest.approx(1, abs=1e-5)
