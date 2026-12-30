"""METEOR of Appendix A.2, with a word table in place of WordNet."""

import pytest
from helpers_agentic_memory_p3 import WordTable, count_chunks
from hypothesis import given
from hypothesis import strategies as st

STEMS = {"dogs": "dog", "running": "run"}
SYNONYMS = [("car", "automobile"), ("big", "large")]


@st.composite
def word_lists(draw):
    """Two lists without repeated words, and the number of words they share."""
    shared = [f"m{n}" for n in range(draw(st.integers(0, 6)))]
    only_prediction = [f"p{n}" for n in range(draw(st.integers(0, 4)))]
    only_reference = [f"r{n}" for n in range(draw(st.integers(0, 4)))]
    prediction = draw(st.permutations(shared + only_prediction))
    reference = draw(st.permutations(shared + only_reference))
    return prediction, reference, len(shared)


@pytest.mark.parametrize(
    ("prediction", "reference", "with_table", "without_table"),
    [
        pytest.param("the cat sat", "the cat sat", 1 - 0.5 / 27, 1 - 0.5 / 27, id="exact"),
        pytest.param("dogs running", "dog run", 1 - 0.5 / 8, 0.0, id="stems"),
        pytest.param("big car", "large automobile", 1 - 0.5 / 8, 0.0, id="synonyms"),
        pytest.param("automobile", "car", 0.5, 0.0, id="synonym_other_way"),
        # Without the table "the" and "drive" match: P = R = 1/2, two chunks.
        pytest.param("the dogs drive car", "the dog drive automobile", 1 - 0.5 / 64, 0.25, id="mixed"),
        pytest.param("stone", "ocean", 0.0, 0.0, id="unrelated"),
    ],
)
def test_words_stems_and_synonyms_align(prediction, reference, with_table, without_table):
    """Appendix A.2 Evaluation Metric "considering synonyms and paraphrases", from the given resource (our decision)."""
    from amem.metrics.meteor import meteor

    table = WordTable(STEMS, SYNONYMS)
    assert meteor(prediction, reference, table) == pytest.approx(with_table)
    assert meteor(prediction, reference, WordTable()) == pytest.approx(without_table)


@pytest.mark.parametrize(
    ("reference", "stems", "synonyms"),
    [
        pytest.param("xa zc", {}, [("xa", "zc"), ("yb", "xa")], id="exact_first"),
        pytest.param("xas zc", {"xas": "xa"}, [("xa", "zc"), ("yb", "xas")], id="stem_first"),
    ],
)
def test_stages_run_in_order(reference, stems, synonyms):
    """Appendix A.2 Evaluation Metric Decided: exact words, then stems, then synonyms.

    The earlier stage takes "xa", so "yb" finds no partner: one match of two words. Synonyms
    first would match both.
    """
    from amem.metrics.meteor import meteor

    score = meteor("xa yb", reference, WordTable(stems, synonyms))
    assert score == pytest.approx(0.25)


@pytest.mark.parametrize(
    ("prediction", "reference", "f_mean"),
    [("the the the", "the", 5 / 6), ("the", "the the the", 5 / 14)],
)
def test_a_word_is_aligned_once(prediction, reference, f_mean):
    """Appendix A.2 Evaluation Metric "aligned unigrams between the candidate and reference": one partner per word."""
    from amem.metrics.meteor import meteor

    assert meteor(prediction, reference, WordTable()) == pytest.approx(f_mean * 0.5)


class FakeLemma:
    def __init__(self, name):
        self._name = name

    def name(self):
        return self._name


class FakeSynset:
    def __init__(self, *names):
        self._names = names

    def lemmas(self):
        return [FakeLemma(name) for name in self._names]

    def lemma_names(self):
        return list(self._names)


class FakeWordNet:
    synset_table = {  # noqa: RUF012
        "car": [FakeSynset("car", "Auto", "motor_car"), FakeSynset("car", "gondola")],
    }

    def synsets(self, word):
        return self.synset_table.get(word, [])


def test_wordnet_lexicon_gives_stems_and_synonyms():
    """Appendix A.2 Evaluation Metric Decided: Porter stems, and WordNet synonyms of every meaning."""
    from amem.metrics.meteor import meteor
    from amem.providers.wordnet_lexicon import WordNetLexicon

    lexicon = WordNetLexicon(wordnet=FakeWordNet())
    assert [lexicon.stem(word) for word in ("running", "ponies")] == ["run", "poni"]
    assert lexicon.list_synonyms("car") - {"car"} == {"auto", "gondola"}
    assert lexicon.list_synonyms("unlisted") - {"unlisted"} == frozenset()
    assert meteor("running car", "runs car", lexicon) == pytest.approx(1 - 0.5 / 8)


@given(word_lists())
def test_score_is_f_mean_less_the_penalty(case):
    """Eq. 21 "Fmean ⋅ (1 − Penalty)" for any lists, 0 when no word is shared."""
    from amem.metrics.meteor import meteor

    prediction, reference, matched = case
    expected = 0.0
    if matched:
        precision = matched / len(prediction)
        recall = matched / len(reference)
        f_mean = 10 * precision * recall / (recall + 9 * precision)
        expected = f_mean * (1 - 0.5 * (count_chunks(prediction, reference) / matched) ** 3)
    score = meteor(" ".join(prediction), " ".join(reference), WordTable())
    assert score == pytest.approx(expected)
    assert 0 <= score < 1


@pytest.mark.parametrize(("prediction", "reference"), [("", ""), ("", "river"), ("river", ""), ("?!", "river")])
def test_text_without_words_scores_zero(prediction, reference):
    """Eq. 21 "Fmean ⋅ (1 − Penalty)" has no matched word here."""
    from amem.metrics.meteor import meteor

    assert meteor(prediction, reference, WordTable()) == 0


@given(matched=st.integers(1, 6), wrong=st.integers(0, 6), missed=st.integers(0, 6))
def test_f_mean_weighs_recall_nine_times(matched, wrong, missed):
    """Eq. 22 "10P ⋅ R (22) R + 9P": one chunk, so the penalty is known."""
    from amem.metrics.meteor import meteor

    shared = [f"m{n}" for n in range(matched)]
    longer = " ".join(shared + [f"p{n}" for n in range(wrong)])
    reference = " ".join(shared + [f"r{n}" for n in range(missed)])
    factor = 1 - 0.5 / matched**3
    precision = matched / (matched + wrong)
    recall = matched / (matched + missed)
    f_mean = meteor(longer, reference, WordTable()) / factor
    assert f_mean == pytest.approx(10 * precision * recall / (recall + 9 * precision))
    swapped = meteor(reference, longer, WordTable()) / factor
    if wrong > missed:
        assert f_mean > swapped
    if wrong == missed:
        assert f_mean == pytest.approx(precision)


@given(st.integers(1, 7).flatmap(lambda size: st.permutations(range(size))))
def test_penalty_is_half_the_cube(order):
    """Eq. 23 "Penalty = 0.5 ⋅": the same words in another order, so that Fmean is 1."""
    from amem.metrics.meteor import meteor

    prediction = [f"w{n}" for n in order]
    reference = sorted(prediction)
    penalty = 1 - meteor(" ".join(prediction), " ".join(reference), WordTable())
    chunks = count_chunks(prediction, reference)
    assert penalty == pytest.approx(0.5 * (chunks / len(order)) ** 3)
    assert 0 < penalty <= 0.5 + 1e-9


@given(st.lists(st.integers(1, 4), min_size=1, max_size=5))
def test_blocks_are_the_chunks(sizes):
    """Eq. 23 "ch is number of chunks, and m is number of matched unigrams".

    Blocks put in reverse order never join.
    """
    from amem.metrics.meteor import meteor

    blocks = [[f"b{n}w{k}" for k in range(size)] for n, size in enumerate(sizes)]
    prediction = " ".join(word for block in blocks for word in block)
    reference = " ".join(word for block in reversed(blocks) for word in block)
    expected = 1 - 0.5 * (len(sizes) / sum(sizes)) ** 3
    assert meteor(prediction, reference, WordTable()) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("prediction", "reference", "precision", "recall", "chunks", "matched"),
    [
        pytest.param("aa bb", "aa bb", 1, 1, 1, 2, id="one_chunk"),
        pytest.param("aa xx bb", "aa bb", 2 / 3, 1, 2, 2, id="gap_in_prediction"),
        pytest.param("aa bb", "aa xx bb", 1, 2 / 3, 2, 2, id="gap_in_reference"),
        pytest.param("bb aa", "aa bb", 1, 1, 2, 2, id="swapped"),
        # The second "aa" is the partner that leaves the fewest chunks.
        pytest.param("aa bb aa", "bb aa", 2 / 3, 1, 1, 2, id="repeated_word"),
        pytest.param("aa", "aa", 1, 1, 1, 1, id="one_word"),
    ],
)
def test_symbols_by_hand(prediction, reference, precision, recall, chunks, matched):
    """Eq. 23 "P is precision, R is recall" and "m is number of matched unigrams"."""
    from amem.metrics.meteor import meteor

    f_mean = 10 * precision * recall / (recall + 9 * precision)
    expected = f_mean * (1 - 0.5 * (chunks / matched) ** 3)
    assert meteor(prediction, reference, WordTable()) == pytest.approx(expected)
