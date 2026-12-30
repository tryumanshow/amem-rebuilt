"""ROUGE-2 as the authors' code reports it; everything else of their way is in amem.memory.official."""

import re
from collections import Counter
from collections.abc import Callable
from itertools import pairwise

from amem.notes._checks import check_text

__all__ = ["official_rouge_2"]

# The package rouge-score leaves words of up to three letters as they are.
LONGEST_UNSTEMMED_WORD = 3


def official_rouge_2(prediction: str, reference: str, stem: Callable[[str], str]) -> float:
    """F value of common word pairs after stemming, where Eq. 20 asks for recall. [official] utils.py:46.

    Args:
        prediction: The predicted answer.
        reference: The reference answer.
        stem: Gives the stem of a word, such as `WordNetLexicon().stem`.

    Returns:
        The score; 0 without a common pair.
    """
    if not callable(stem):
        raise TypeError(f"stem must be a function, not {type(stem).__name__}")

    def count_pairs(text: str) -> Counter[tuple[str, str]]:
        words = re.findall(r"[a-z0-9]+", text.lower())
        return Counter(pairwise(stem(word) if len(word) > LONGEST_UNSTEMMED_WORD else word for word in words))

    predicted_pairs = count_pairs(check_text("prediction", prediction))
    reference_pairs = count_pairs(check_text("reference", reference))
    common = (predicted_pairs & reference_pairs).total()
    if common == 0:
        return 0.0
    precision = common / predicted_pairs.total()
    recall = common / reference_pairs.total()
    return 2 * precision * recall / (precision + recall)
