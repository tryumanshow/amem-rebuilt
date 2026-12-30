def test_synonym_stage_aligns_as_many_words_as_possible():
    import pytest

    from amem.metrics.meteor import meteor

    class Table:
        synonyms = {
            "joyful": {"happy", "cheerful"},
            "glad": {"happy"},
            "happy": {"joyful", "glad"},
            "cheerful": {"joyful"},
        }

        def stem(self, word):
            return word

        def list_synonyms(self, word):
            return frozenset(self.synonyms.get(word, set()))

    # joyful-cheerful and glad-happy: both words match, P = R = 1, two chunks of two matches.
    assert meteor("joyful glad", "happy cheerful", Table()) == pytest.approx(0.5)
