"""Porter stems and WordNet synonyms for METEOR."""

from typing import Any

from amem.notes._checks import check_text
from amem.notes.errors import AmemError

__all__ = ["WordNetLexicon"]


def _load_stemmer() -> Any:
    """The Porter stemmer of NLTK."""
    try:
        from nltk.stem import PorterStemmer
    except ImportError as error:
        raise AmemError("install the extra: pip install 'amem[meteor]'") from error
    return PorterStemmer()


def _load_wordnet() -> Any:
    """The WordNet reader of NLTK, with its files checked."""
    try:
        from nltk.corpus import wordnet
    except ImportError as error:
        raise AmemError("install the extra: pip install 'amem[meteor]'") from error
    try:
        wordnet.ensure_loaded()
    except LookupError as error:
        raise AmemError("the WordNet files are missing: python -m nltk.downloader wordnet") from error
    return wordnet


class WordNetLexicon:
    """Word forms from NLTK; needs the extra `meteor` and the NLTK resource `wordnet`."""

    def __init__(self, stemmer: Any = None, wordnet: Any = None) -> None:
        """Open the resources.

        Args:
            stemmer: Object with `stem(word)`; by default the Porter stemmer of NLTK.
            wordnet: Object with `synsets(word)`; by default the WordNet reader of NLTK.
        """
        self._stemmer = _load_stemmer() if stemmer is None else stemmer
        self._wordnet = _load_wordnet() if wordnet is None else wordnet
        if not callable(getattr(self._stemmer, "stem", None)):
            raise TypeError("stemmer must have the method stem")
        if not callable(getattr(self._wordnet, "synsets", None)):
            raise TypeError("wordnet must have the method synsets")

    def stem(self, word: str) -> str:
        """Stem of a word.

        Args:
            word: The word in lower case.

        Returns:
            Its stem.
        """
        return str(self._stemmer.stem(check_text("word", word)))

    def list_synonyms(self, word: str) -> frozenset[str]:
        """Words that share a meaning with a word.

        Args:
            word: The word in lower case.

        Returns:
            Its synonyms in lower case, single words only.
        """
        synsets = self._wordnet.synsets(check_text("word", word))
        names = {name.lower() for synset in synsets for name in synset.lemma_names()}
        return frozenset(name for name in names if "_" not in name)
