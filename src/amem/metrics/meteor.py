"""METEOR (Eq. 21 to 23): aligned words with a penalty for scattered matches."""

from collections import deque
from collections.abc import Callable, Sequence
from typing import Protocol

from amem.metrics.overlap import split_words
from amem.notes._checks import check_text

__all__ = ["Lexicon", "meteor"]


class Lexicon(Protocol):
    """Word forms that count as a match besides the same word."""

    def stem(self, word: str) -> str:
        """Stem of a word.

        Args:
            word: The word in lower case.

        Returns:
            Its stem.
        """
        ...

    def list_synonyms(self, word: str) -> frozenset[str]:
        """Words that share a meaning with a word.

        Args:
            word: The word in lower case.

        Returns:
            Its synonyms in lower case.
        """
        ...


def _align(predicted: Sequence[str], reference: Sequence[str], lexicon: Lexicon) -> dict[int, int]:
    """Pair words one to one, in three stages: as many as a stage can, the longest runs first."""
    synonyms = {word: lexicon.list_synonyms(word) for word in {*predicted, *reference}}
    stems = {word: lexicon.stem(word) for word in synonyms}
    alignment: dict[int, int] = {}
    # Our choice: same words, then stems, then synonyms, as in the METEOR paper.
    # This paper does not say which words match.
    _pair_runs(predicted, reference, alignment, lambda left, right: left == right)
    _pair_runs(predicted, reference, alignment, lambda left, right: stems[left] == stems[right])

    def is_synonym(left: str, right: str) -> bool:
        return left in synonyms[right] or right in synonyms[left]

    # The same words and the same stems find all their partners. A synonym can take the only partner of another.
    fixed = dict(alignment)
    _pair_runs(predicted, reference, alignment, is_synonym)
    columns = [column for column in range(len(reference)) if column not in fixed.values()]
    pairs = {row: column for row, column in alignment.items() if row not in fixed}
    for row in range(len(predicted)):
        if row not in fixed and row not in pairs:
            pairs |= _free_a_partner(row, pairs, lambda r, c: is_synonym(predicted[r], reference[c]), columns)
    return fixed | pairs


def _pair_runs(
    predicted: Sequence[str],
    reference: Sequence[str],
    alignment: dict[int, int],
    is_match: Callable[[str, str], bool],
) -> None:
    """Add pairs of matching words to the alignment, the longest runs first."""
    while run := _find_longest_run(predicted, reference, alignment, is_match):
        alignment.update(run)


def _free_a_partner(
    start: int, pairs: dict[int, int], is_match: Callable[[int, int], bool], columns: Sequence[int]
) -> dict[int, int]:
    """New partners for a free word and for the words that make room for it; empty if there is no way."""
    row_of = {column: row for row, column in pairs.items()}
    wanted_by: dict[int, int] = {}
    waiting = deque([start])
    while waiting:
        row = waiting.popleft()
        for column in columns:
            if column in wanted_by or not is_match(row, column):
                continue
            wanted_by[column] = row
            if column in row_of:
                waiting.append(row_of[column])
                continue
            moved = {row: column}
            while row != start:
                column = pairs[row]
                row = wanted_by[column]
                moved[row] = column
            return moved
    return {}


def _find_longest_run(
    predicted: Sequence[str],
    reference: Sequence[str],
    alignment: dict[int, int],
    is_match: Callable[[str, str], bool],
) -> dict[int, int]:
    """The longest stretch of neighboring free words that match pair by pair; the first of equal ones."""
    taken = set(alignment.values())
    best_length, best_end = 0, (0, 0)
    previous_lengths = [0] * (len(reference) + 1)
    for row, left in enumerate(predicted):
        lengths = [0] * (len(reference) + 1)
        for column, right in enumerate(reference):
            if row in alignment or column in taken or not is_match(left, right):
                continue
            lengths[column + 1] = previous_lengths[column] + 1
            if lengths[column + 1] > best_length:
                best_length, best_end = lengths[column + 1], (row, column)
        previous_lengths = lengths
    return {best_end[0] - offset: best_end[1] - offset for offset in range(best_length)}


def _count_chunks(alignment: dict[int, int]) -> int:
    """Number of stretches in which both texts run on side by side."""
    # -2 stands for "the word before is not aligned": no column is one more than it.
    return sum(alignment.get(row - 1, -2) != column - 1 for row, column in alignment.items())


def meteor(prediction: str, reference: str, lexicon: Lexicon) -> float:
    """Score of the word alignment: same words first, then same stems, then synonyms.

    Args:
        prediction: The predicted answer.
        reference: The reference answer.
        lexicon: Gives stems and synonyms.

    Returns:
        The score from 0 to 1; 0 without a match.
    """
    predicted_words = split_words(check_text("prediction", prediction))
    reference_words = split_words(check_text("reference", reference))
    if not callable(getattr(lexicon, "stem", None)) or not callable(getattr(lexicon, "list_synonyms", None)):
        raise TypeError("lexicon must have the methods stem and list_synonyms")
    alignment = _align(predicted_words, reference_words, lexicon)
    if not alignment:
        return 0.0
    match_count = len(alignment)
    precision = match_count / len(predicted_words)
    recall = match_count / len(reference_words)
    f_mean = 10 * precision * recall / (recall + 9 * precision)  # Eq. 22
    penalty = 0.5 * (_count_chunks(alignment) / match_count) ** 3  # Eq. 23
    return f_mean * (1 - penalty)
