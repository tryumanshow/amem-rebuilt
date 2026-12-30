"""Scores by common words: F1, BLEU-1, ROUGE-L and ROUGE-2 (Appendix A.2). All are from 0 to 1."""

import math
import re
from collections import Counter
from collections.abc import Sequence
from itertools import pairwise

from amem.notes._checks import check_text, check_texts

__all__ = ["bleu_1", "corpus_bleu_1", "f1_score", "rouge_2", "rouge_l", "split_words"]


def split_words(text: str) -> list[str]:
    """Cut text into the words the scores count.

    Args:
        text: The text.

    Returns:
        Runs of letters and digits in lower case.

    Raises:
        TypeError: If `text` is not text.
    """
    # Our choice: lower case, letters and digits only, articles kept. The paper does not say how it cuts text into
    # words.
    return re.findall(r"[^\W_]+", check_text("text", text).lower())


def f1_score(prediction: str, reference: str) -> float:
    """Harmonic mean of the precision and recall of words (Eq. 11 to 13).

    Args:
        prediction: The predicted answer.
        reference: The reference answer.

    Returns:
        The score; 0 without a common word.
    """
    predicted_words = split_words(check_text("prediction", prediction))
    reference_words = split_words(check_text("reference", reference))
    true_positives = (Counter(predicted_words) & Counter(reference_words)).total()
    if true_positives == 0:
        return 0.0
    precision = true_positives / len(predicted_words)
    recall = true_positives / len(reference_words)
    return 2 * precision * recall / (precision + recall)


def bleu_1(prediction: str, references: str | Sequence[str]) -> float:
    """Clipped word precision of one prediction times the brevity penalty (Eq. 14 to 16).

    Args:
        prediction: The predicted answer.
        references: The reference answer, or several.

    Returns:
        The score; 0 for an empty prediction. Of several references the one closest in length sets the penalty.

    Raises:
        ValueError: If there is no reference.
    """
    check_text("prediction", prediction)
    return corpus_bleu_1([prediction], [_list_references(references)])


def corpus_bleu_1(predictions: Sequence[str], references: Sequence[str | Sequence[str]]) -> float:
    """BLEU-1 of several predictions together: Eq. 16 sums over all of them before it divides.

    Args:
        predictions: The predicted answers.
        references: For each prediction its reference answer, or several.

    Returns:
        The score; 0 if no prediction has a word.

    Raises:
        ValueError: If there is no prediction, a prediction has no reference, or the numbers of both differ.
    """
    prediction_texts = check_texts("predictions", predictions)
    if isinstance(references, str) or not isinstance(references, Sequence):
        raise TypeError(f"references must be a sequence, not {type(references).__name__}")
    if not prediction_texts:
        raise ValueError("predictions must hold at least one text")
    if len(prediction_texts) != len(references):
        raise ValueError(f"references must have one entry for each of the {len(prediction_texts)} predictions")
    match_count = candidate_length = reference_length = 0
    for prediction, own_references in zip(prediction_texts, references, strict=True):
        words = split_words(prediction)
        word_lists = [split_words(text) for text in _list_references(own_references)]
        largest_counts: Counter[str] = Counter()
        for reference_words in word_lists:
            largest_counts |= Counter(reference_words)
        match_count += (Counter(words) & largest_counts).total()
        candidate_length += len(words)
        reference_length += _closest_length(len(words), [len(reference_words) for reference_words in word_lists])
    if match_count == 0:
        return 0.0
    precision = match_count / candidate_length
    if candidate_length > reference_length:
        return precision
    return precision * math.exp(1 - reference_length / candidate_length)


def _list_references(references: str | Sequence[str]) -> tuple[str, ...]:
    """The references of one prediction, at least one."""
    texts = (references,) if isinstance(references, str) else check_texts("references", references)
    if not texts:
        raise ValueError("references must hold at least one text")
    return texts


def _closest_length(length: int, reference_lengths: Sequence[int]) -> int:
    """The reference length closest to a length, the shorter one of two."""
    return min(reference_lengths, key=lambda reference_length: (abs(reference_length - length), reference_length))


def _common_subsequence_length(left: Sequence[str], right: Sequence[str]) -> int:
    """Length of the longest common subsequence."""
    lengths = [0] * (len(right) + 1)
    for left_word in left:
        diagonal = 0
        for column, right_word in enumerate(right, start=1):
            above = lengths[column]
            lengths[column] = diagonal + 1 if left_word == right_word else max(above, lengths[column - 1])
            diagonal = above
    return lengths[-1]


# Our choice: beta = 1 weighs recall and precision alike, because the paper gives no value.
def rouge_l(prediction: str, reference: str, beta: float = 1.0) -> float:
    """Longest common subsequence of words, recall and precision combined (Eq. 17 to 19).

    Args:
        prediction: The predicted answer.
        reference: The reference answer.
        beta: Weight of recall against precision; the paper does not give it.

    Returns:
        The score; 0 without a common word.

    Raises:
        ValueError: If `beta` is not above 0 or its square is not finite.
    """
    predicted_words = split_words(check_text("prediction", prediction))
    reference_words = split_words(check_text("reference", reference))
    if isinstance(beta, bool) or not isinstance(beta, int | float):
        raise TypeError(f"beta must be a number, not {type(beta).__name__}")
    if beta <= 0 or not 0 < float(beta) * float(beta) < math.inf:
        raise ValueError(f"beta must be above 0 with a finite square, not {beta}")
    common_length = _common_subsequence_length(predicted_words, reference_words)
    if common_length == 0:
        return 0.0
    recall = common_length / len(reference_words)
    precision = common_length / len(predicted_words)
    return (1 + beta**2) * recall * precision / (recall + beta**2 * precision)


def rouge_2(prediction: str, reference: str) -> float:
    """Share of the word pairs of the reference that the prediction repeats (Eq. 20).

    Args:
        prediction: The predicted answer.
        reference: The reference answer.

    Returns:
        The score; 0 if the reference has fewer than two words.
    """
    predicted_pairs = Counter(pairwise(split_words(check_text("prediction", prediction))))
    reference_pairs = Counter(pairwise(split_words(check_text("reference", reference))))
    if not reference_pairs:
        return 0.0
    return (predicted_pairs & reference_pairs).total() / reference_pairs.total()
