"""F1, BLEU-1, ROUGE-L and ROUGE-2 of Appendix A.2, against values worked out by hand."""

import math
from collections import Counter
from itertools import combinations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

WORDS = st.sampled_from(["red", "blue", "green", "gold"])
TEXTS = st.lists(WORDS, min_size=1, max_size=6)
# The first example also pays for importing the package.
NO_DEADLINE = settings(deadline=None)


def longest_common(left, right):
    """Length of the longest common subsequence, by trying every subsequence of the left list."""
    for size in range(min(len(left), len(right)), 0, -1):
        found = set(combinations(right, size))
        if any(part in found for part in combinations(left, size)):
            return size
    return 0


@pytest.mark.parametrize(
    ("prediction", "reference", "expected"),
    [
        pytest.param("red blue green", "red blue", 0.8, id="all-found-one-extra"),
        pytest.param("red", "red blue green gold", 0.4, id="harmonic-not-arithmetic"),
        pytest.param("red blue", "blue red", 1.0, id="order-is-free"),
        pytest.param("red", "blue", 0.0, id="nothing-shared"),
    ],
)
def test_f1_is_harmonic_mean(prediction, reference, expected):
    """Appendix A.2 Evaluation Metric "the harmonic mean of precision and recall"."""
    from amem.metrics.overlap import f1_score

    assert f1_score(prediction, reference) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("text", "words"),
    [
        pytest.param("The CAT", ["the", "cat"], id="lower-case-article-kept"),
        pytest.param("New-York, 2023!", ["new", "york", "2023"], id="punctuation"),
        pytest.param("Caroline's 3rd", ["caroline", "s", "3rd"], id="apostrophe-letters-with-digits"),
        pytest.param("snake_case", ["snake", "case"], id="underscore"),
        pytest.param("Café 사진", ["café", "사진"], id="other-letters"),
        pytest.param("tea tea", ["tea", "tea"], id="repeats-stay"),
        pytest.param("", [], id="empty"),
        pytest.param(" ?!\n", [], id="no-token"),
    ],
)
def test_words_of_a_text(text, words):
    """Eq. 11 Decided: lower case, runs of letters and digits."""
    from amem.metrics.overlap import split_words

    assert split_words(text) == words


@pytest.mark.parametrize(
    ("prediction", "reference", "expected"),
    [
        pytest.param("Photography!", "photography", 1.0, id="case-and-punctuation"),
        pytest.param("the cat", "cat", 2 / 3, id="article-counts"),
        pytest.param("tea tea tea", "tea milk", 0.4, id="repeats-in-prediction-only"),
        pytest.param("tea tea tea", "tea tea milk", 2 / 3, id="repeats-in-both"),
    ],
)
def test_f1_counts_shared_tokens(prediction, reference, expected):
    """Eq. 11 Decided: repeated tokens count as often as they appear in both."""
    from amem.metrics.overlap import f1_score

    assert f1_score(prediction, reference) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("prediction", "reference"), [("", "red"), ("red", ""), ("", ""), ("?!", "red"), ("red", "...")]
)
def test_text_without_token_scores_zero(prediction, reference):
    """Eq. 11 Decided: a score is 0 when either text has no token."""
    from amem.metrics.overlap import bleu_1, f1_score, rouge_2, rouge_l

    scores = [metric(prediction, reference) for metric in (f1_score, bleu_1, rouge_l, rouge_2)]
    assert scores == [0.0, 0.0, 0.0, 0.0]


@NO_DEADLINE
@given(prediction=TEXTS, reference=TEXTS)
def test_f1_formula(prediction, reference):
    """Eq. 11 Decided: Eq. 11 over token counts; symmetric, 1 only for equal bags."""
    from amem.metrics.overlap import f1_score

    shared = (Counter(prediction) & Counter(reference)).total()
    precision, recall = shared / len(prediction), shared / len(reference)
    expected = 2 * precision * recall / (precision + recall) if shared else 0.0
    score = f1_score(" ".join(prediction), " ".join(reference))

    assert score == pytest.approx(expected)
    assert score == pytest.approx(f1_score(" ".join(reference), " ".join(prediction)))
    assert (score == pytest.approx(1.0)) == (Counter(prediction) == Counter(reference))


@NO_DEADLINE
@given(reference=TEXTS, data=st.data())
def test_missed_words_lower_recall(reference, data):
    """Eq. 13 Decided: with precision 1, F1 = 2r / (1 + r) for recall r = found / reference."""
    from amem.metrics.overlap import f1_score

    found = data.draw(st.integers(1, len(reference)))
    recall = found / len(reference)
    score = f1_score(" ".join(reference[:found]), " ".join(reference))

    assert score == pytest.approx(2 * recall / (1 + recall))


@pytest.mark.parametrize(
    ("prediction", "reference", "expected"),
    [
        pytest.param("red blue green", "red blue", 2 / 3, id="precision-not-recall"),
        pytest.param("Blue, RED", "red blue", 1.0, id="order-case-punctuation"),
        pytest.param("red gold", "blue green", 0.0, id="nothing-shared"),
        pytest.param("the the the the the the the", "the cat is on the mat", 2 / 7, id="repeats-are-clipped"),
    ],
)
def test_bleu_1_is_unigram_precision(prediction, reference, expected):
    """Appendix A.2 Evaluation Metric "evaluating the precision of unigram matches"."""
    from amem.metrics.overlap import bleu_1

    assert bleu_1(prediction, reference) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("prediction", "expected"),
    [
        pytest.param("red", math.exp(-2), id="much-shorter"),
        pytest.param("red blue", math.exp(-0.5), id="one-shorter"),
        pytest.param("red blue green", 1.0, id="same-length"),
        pytest.param("red blue green gold", 3 / 4, id="one-longer-no-penalty"),
    ],
)
def test_short_answers_are_penalised(prediction, expected):
    """Eq. 15: factor 1 when longer than the reference, e^(1-r/c) otherwise."""
    # Eq. 15 "BP = \begin{cases} 1 & \text{if } c > r"
    from amem.metrics.overlap import bleu_1

    assert bleu_1(prediction, "red blue green") == pytest.approx(expected)


@NO_DEADLINE
@given(c=st.integers(1, 12), r=st.integers(1, 12))
def test_brevity_penalty(c, r):
    """Eq. 15: one repeated word leaves only the two lengths."""
    # Eq. 15 "BP = \begin{cases} 1 & \text{if } c > r"
    from amem.metrics.overlap import bleu_1

    expected = r / c if c > r else math.exp(1 - r / c)
    assert bleu_1("tea " * c, "tea " * r) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("prediction", "references", "expected"),
    [
        pytest.param("tea tea tea", ["tea tea milk", "tea milk milk"], 2 / 3, id="maximum-not-sum"),
        pytest.param("tea tea tea", ["tea milk milk", "tea tea milk"], 2 / 3, id="maximum-in-last"),
        pytest.param("red blue", ("red cat", "blue dog"), 1.0, id="words-from-both"),
        pytest.param("red blue green gold", ["red blue", "green"], 3 / 4, id="longer-than-every-reference"),
        pytest.param("red blue", ["red cat"], 1 / 2, id="one-reference-in-a-list"),
    ],
)
def test_counts_use_best_reference(prediction, references, expected):
    """Eq. 16 "is the maximum count in any reference"."""
    from amem.metrics.overlap import bleu_1

    assert bleu_1(prediction, references) == pytest.approx(expected)


@NO_DEADLINE
@given(prediction=TEXTS, size=st.integers(1, 6), data=st.data())
def test_clipped_precision(prediction, size, data):
    """Eq. 16 "c is candidate length, r is reference length": references of one length r."""
    from amem.metrics.overlap import bleu_1

    references = data.draw(st.lists(st.lists(WORDS, min_size=size, max_size=size), min_size=1, max_size=3))
    clipped = sum(
        min(count, max(reference.count(word) for reference in references))
        for word, count in Counter(prediction).items()
    )
    penalty = 1.0 if len(prediction) > size else math.exp(1 - size / len(prediction))
    score = bleu_1(" ".join(prediction), [" ".join(reference) for reference in references])

    assert score == pytest.approx(penalty * clipped / len(prediction))


# Reference "red blue green gold", candidate "red green blue": LCS 2, recall 2/4, precision 2/3.
@pytest.mark.parametrize(
    ("beta", "expected"),
    [
        pytest.param(1e6, 1 / 2, id="recall-alone"),
        pytest.param(1e-6, 2 / 3, id="precision-alone"),
        pytest.param(1.0, 4 / 7, id="both"),
        pytest.param(2.0, 10 / 19, id="recall-weighs-more"),
    ],
)
def test_rouge_l_sides(beta, expected):
    """Eq. 18 "LCS(X, Y ) Rl = (18) ∣X∣", Eq. 19 "X is reference text, Y is candidate text"."""
    from amem.metrics.overlap import rouge_l

    assert rouge_l("red green blue", "red blue green gold", beta=beta) == pytest.approx(expected, rel=1e-6)


@pytest.mark.parametrize(
    ("prediction", "reference", "expected"),
    [
        pytest.param("red gold", "red blue green gold", 2 / 3, id="gaps-allowed"),
        pytest.param("gold green blue red", "red blue green gold", 1 / 4, id="reversed"),
        pytest.param("Red, blue.", "red blue", 1.0, id="equal"),
        pytest.param("red", "blue", 0.0, id="nothing-shared"),
    ],
)
def test_rouge_l_uses_common_subsequence(prediction, reference, expected):
    """Eq. 19 "LCS is the Longest Common Subsequence"."""
    from amem.metrics.overlap import rouge_l

    assert rouge_l(prediction, reference) == pytest.approx(expected)


@pytest.mark.parametrize("beta", [1e6, 1e-6, 1.0])
@NO_DEADLINE
@given(prediction=TEXTS, reference=TEXTS)
def test_rouge_l_formula(beta, prediction, reference):
    """Eq. 18 "LCS(X, Y ) Rl = (18) ∣X∣", Eq. 19 "X is reference text, Y is candidate text"."""
    from amem.metrics.overlap import rouge_l

    common = longest_common(reference, prediction)
    recall, precision = common / len(reference), common / len(prediction)
    weight = beta**2
    expected = (1 + weight) * recall * precision / (recall + weight * precision) if common else 0.0

    assert rouge_l(" ".join(prediction), " ".join(reference), beta=beta) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("prediction", "reference", "expected"),
    [
        pytest.param("red blue green", "red blue gold green", 1 / 3, id="share-of-reference-bigrams"),
        pytest.param("gold red blue green", "red blue", 1.0, id="extra-words-are-free"),
        pytest.param("blue red", "red blue", 0.0, id="order-matters"),
        pytest.param("tea tea", "tea tea tea", 1 / 2, id="repeats-in-reference"),
        pytest.param("tea tea tea tea", "tea tea milk", 1 / 2, id="repeats-are-clipped"),
        pytest.param("Red, BLUE", "red blue", 1.0, id="case-and-punctuation"),
        pytest.param("red", "red blue", 0.0, id="one-word-prediction"),
        pytest.param("red", "red", 0.0, id="reference-without-bigram"),
    ],
)
def test_rouge_2_is_bigram_overlap(prediction, reference, expected):
    """Appendix A.2 Evaluation Metric "the overlap of bigrams between the generated and reference texts"."""
    from amem.metrics.overlap import rouge_2

    assert rouge_2(prediction, reference) == pytest.approx(expected)
