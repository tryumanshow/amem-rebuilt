"""F1, BLEU-1, ROUGE-L and ROUGE-2 of Appendix A.2, against values worked out by hand."""

import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

WORDS = st.lists(st.sampled_from(["red", "cat", "sat", "on", "mat"]), min_size=1, max_size=8)
COUNTS = st.integers(min_value=1, max_value=12)


@pytest.mark.parametrize(
    ("prediction", "reference", "precision"),
    [
        ("photography", "photography", 1.0),
        ("photography club", "photography", 1 / 2),
        ("red cat sat down", "cat", 1 / 4),
        ("cat cat cat", "cat", 1 / 3),
        ("cat cat dog", "cat cat", 2 / 3),
    ],
)
def test_precision_counts_false_positives(prediction, reference, precision):
    """Decided: repeated tokens count as often as they appear in both.

    Every reference token is found, so recall is 1 and F1 = 2P / (1 + P).
    """
    from amem.metrics.overlap import f1_score

    assert f1_score(prediction, reference) == pytest.approx(2 * precision / (1 + precision))


@settings(deadline=None)
@given(reference=WORDS, extra=st.integers(min_value=0, max_value=10))
def test_precision_falls_with_extra_words(reference, extra):
    """Decided: with n reference tokens all found and e others, P = n / (n + e)."""
    from amem.metrics.overlap import f1_score

    score = f1_score(" ".join(reference + ["zebra"] * extra), " ".join(reference))
    assert score / (2 - score) == pytest.approx(len(reference) / (len(reference) + extra))


@pytest.mark.parametrize(
    ("prediction", "reference", "expected"),
    [
        ("Photography!", "photography", 1.0),
        ("sat cat red", "red cat sat", 1.0),
        ("the cat", "cat", 2 / 3),
        ("7 May, 2023", "7 may 2023", 1.0),
        ("well-known", "well known", 1.0),
        ("photo", "photography", 0.0),
        ("dog", "cat", 0.0),
        ("red cat", "red dog sat down", 1 / 3),
        ("", "cat", 0.0),
        ("cat", "", 0.0),
        ("", "", 0.0),
        ("?!", "...", 0.0),
    ],
)
def test_f1_matches_tokens(prediction, reference, expected):
    """Decided: lower case, no punctuation, articles kept, 0 without tokens."""
    from amem.metrics.overlap import f1_score

    assert f1_score(prediction, reference) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("The CAT, sat.", ["the", "cat", "sat"]),
        ("Don't stop", ["don", "t", "stop"]),
        ("snake_case 3.5x", ["snake", "case", "3", "5x"]),
        ("cat cat", ["cat", "cat"]),
        (" \n\t", []),
        ("--", []),
        ("", []),
    ],
)
def test_text_is_cut_into_words(text, words):
    """Decided: runs of letters and digits in lower case."""
    from amem.metrics.overlap import split_words

    assert split_words(text) == words


@pytest.mark.parametrize(
    ("prediction", "references", "expected"),
    [
        ("red cat", "red cat", 1.0),
        ("red cat sat down", "red cat", 1 / 2),
        ("red cat", "red cat sat down", math.exp(-1)),
        ("red dog", "red cat sat down", math.exp(-1) / 2),
        ("dog", "cat", 0.0),
        ("", "cat", 0.0),
        ("cat", "", 0.0),
    ],
)
def test_bleu_is_penalty_times_precision(prediction, references, expected):
    """BLEU-1 = BP exp(wn log pn) with the single weight 1; no match gives 0, not an error."""
    # "BP \cdot \exp(\sum_{n=1}^{1} w_n \log p_n)"
    from amem.metrics.overlap import bleu_1

    assert bleu_1(prediction, references) == pytest.approx(expected)


@settings(deadline=None)
@given(shared=COUNTS, wrong=st.integers(min_value=0, max_value=12), missing=st.integers(min_value=0, max_value=12))
def test_bleu_value(shared, wrong, missing):
    """The value follows from the lengths and the number of shared words."""
    # "BP \cdot \exp(\sum_{n=1}^{1} w_n \log p_n)"
    from amem.metrics.overlap import bleu_1

    candidate_length, reference_length = shared + wrong, shared + missing
    penalty = 1.0 if candidate_length > reference_length else math.exp(1 - reference_length / candidate_length)
    score = bleu_1("cat " * shared + "dog " * wrong, "cat " * shared + "emu " * missing)
    assert score == pytest.approx(penalty * shared / candidate_length)


@pytest.mark.parametrize(
    ("prediction", "references", "expected"),
    [
        ("the the the the the the the", "The cat is on the mat.", 2 / 7),
        ("the the the", ["the cat sat", "the the dog"], 2 / 3),
        ("red cat", ["red dog", "big cat"], 1.0),
        ("red cat", ["red cat"], 1.0),
        ("Red, cat!", "red cat", 1.0),
    ],
)
def test_counts_are_clipped(prediction, references, expected):
    """Decided: a word counts at most as often as in the reference that has it most."""
    from amem.metrics.overlap import bleu_1

    assert bleu_1(prediction, references) == pytest.approx(expected)


@settings(deadline=None)
@given(in_reference=COUNTS, surplus=COUNTS)
def test_repeating_a_word_does_not_help(in_reference, surplus):
    """Decided: min(h, m) / h for one word; the candidate is longer, so BP = 1."""
    from amem.metrics.overlap import bleu_1

    said = in_reference + surplus
    assert bleu_1("cat " * said, "cat " * in_reference) == pytest.approx(in_reference / said)


@pytest.mark.parametrize(
    ("prediction", "reference", "expected"),
    [
        ("red big cat has sat", "red cat sat", 3 / 4),
        ("sat cat red", "red cat sat", 1 / 3),
        ("cat red cat sat red", "red cat red sat cat", 3 / 5),
        ("The CAT.", "the cat", 1.0),
        ("the cat", "cat", 2 / 3),
        ("dog", "cat", 0.0),
        ("", "cat", 0.0),
        ("cat", "", 0.0),
        ("", "", 0.0),
    ],
)
def test_longest_common_subsequence(prediction, reference, expected):
    """Decided: tokens in order, gaps allowed; 0 when either text has no token."""
    from amem.metrics.overlap import rouge_l

    assert rouge_l(prediction, reference) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("options", "expected"),
    [({}, 2 / 3), ({"beta": 1.0}, 2 / 3), ({"beta": 2.0}, 2.5 / 4.5), ({"beta": 0.5}, 0.625 / 0.75)],
)
def test_beta_weighs_recall(options, expected):
    """Decided: beta is a parameter, 1 by default. Here recall = 1/2 and precision = 1."""
    from amem.metrics.overlap import rouge_l

    assert rouge_l("red cat", "red cat sat down", **options) == pytest.approx(expected)


@settings(deadline=None)
@given(
    shared=COUNTS,
    wrong=st.integers(min_value=0, max_value=12),
    missing=st.integers(min_value=0, max_value=12),
    beta=st.floats(min_value=0.1, max_value=10),
)
def test_weighted_mean(shared, wrong, missing, beta):
    """Decided: (1 + b^2) R P / (R + b^2 P), between recall and precision."""
    from amem.metrics.overlap import rouge_l

    recall, precision = shared / (shared + missing), shared / (shared + wrong)
    score = rouge_l("cat " * shared + "dog " * wrong, "cat " * shared + "emu " * missing, beta=beta)
    assert score == pytest.approx((1 + beta**2) * recall * precision / (recall + beta**2 * precision))
    assert min(recall, precision) - 1e-9 <= score <= max(recall, precision) + 1e-9


@pytest.mark.parametrize(
    ("prediction", "reference", "precision"),
    [("red cat", "red cat", 1.0), ("red big cat now", "red cat", 1 / 2), ("cat cat cat", "cat", 1 / 3)],
)
def test_precision_divides_by_candidate_length(prediction, reference, precision):
    """The whole reference is a subsequence, so R = 1 and the score is 2P / (1 + P)."""
    # "P_l = \frac{\text{LCS}(X,Y)}{|Y|}"
    from amem.metrics.overlap import rouge_l

    assert rouge_l(prediction, reference) == pytest.approx(2 * precision / (1 + precision))


@settings(deadline=None)
@given(reference=WORDS, gaps=st.lists(st.integers(min_value=0, max_value=3), min_size=8, max_size=8))
def test_words_in_between_lower_precision(reference, gaps):
    """Foreign words between the reference words only lengthen the candidate Y."""
    # "P_l = \frac{\text{LCS}(X,Y)}{|Y|}"
    from amem.metrics.overlap import rouge_l

    candidate = [part for word, gap in zip(reference, gaps, strict=False) for part in [word, *["zebra"] * gap]]
    score = rouge_l(" ".join(candidate), " ".join(reference))
    assert score / (2 - score) == pytest.approx(len(reference) / len(candidate))


@pytest.mark.parametrize(
    ("prediction", "reference", "expected"),
    [
        ("red cat sat", "red cat sat", 1.0),
        ("we saw red cat sat down there", "red cat sat", 1.0),
        ("red cat", "red cat sat down", 1 / 3),
        ("cat red", "red cat", 0.0),
        ("red big cat", "red cat", 0.0),
        ("red cat", "red cat red cat", 1 / 3),
        ("red cat red cat red cat", "red cat sat", 1 / 2),
        ("Red, cat!", "red cat", 1.0),
        ("cat", "red cat", 0.0),
        ("red cat", "cat", 0.0),
        ("", "red cat", 0.0),
        ("red cat", "", 0.0),
    ],
)
def test_share_of_reference_bigrams(prediction, reference, expected):
    """A recall: clipped matches over the bigrams of the reference; without a bigram, 0."""
    # "min(Countref (bigram), Countcand (bigram))"
    from amem.metrics.overlap import rouge_2

    assert rouge_2(prediction, reference) == pytest.approx(expected)


@settings(deadline=None)
@given(in_reference=st.integers(min_value=2, max_value=12), said=COUNTS, extra=st.integers(min_value=0, max_value=5))
def test_repeated_bigram(in_reference, said, extra):
    """One bigram: min(ref, cand) / ref, whatever else the candidate says."""
    # "min(Countref (bigram), Countcand (bigram))"
    from amem.metrics.overlap import rouge_2

    score = rouge_2("cat " * said + "dog " * extra, "cat " * in_reference)
    assert score == pytest.approx(min(in_reference - 1, said - 1) / (in_reference - 1))
