"""The number of retrieved notes k: the general value and Table 8."""

import pytest
from helpers_config_p2 import CATEGORIES, CELLS, TABLE_8, build_memory


def test_default_k_constant():
    """§4.2 Implementation Details "we primarily employ k=10 for top-k memory selection"."""
    from amem.settings.config import DEFAULT_K

    assert DEFAULT_K == 10


@pytest.mark.parametrize(("stored", "expected"), [(9, 9), (10, 10), (11, 10), (13, 10)])
def test_queries_use_ten_notes_by_default(stored, expected):
    """§4.2 Implementation Details "primarily employ k=10 for top-k memory selection", on both sides of 10."""
    memory = build_memory(stored)

    retrieved = memory.retrieve("diary entry")
    answer = memory.answer("diary entry")

    assert len(retrieved) == expected
    assert len({hit.note.id for hit in retrieved}) == expected
    assert [hit.note.id for hit in answer.retrieved] == [hit.note.id for hit in retrieved]


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize("model_name", ["DeepSeek-R1-32B", "Claude 3.0 Haiku", "Claude 3.5 Haiku", "GPT-4", ""])
def test_unlisted_model_uses_ten(model_name, category):
    """§4.2 Implementation Details Decided: 10 everywhere Table 8 has no value; part of a listed name is not it."""
    from amem.settings.config import retrieval_k

    assert retrieval_k(model_name, category) == 10


@pytest.mark.parametrize("model_name", ["GPT-4o-mini", "Llama3.2-3b", "DeepSeek-R1-32B"])
def test_unlisted_category_uses_ten(model_name):
    """§4.2 Implementation Details Decided: Table 8 for the categories it lists, 10 everywhere else."""
    from amem.settings.config import retrieval_k

    assert retrieval_k(model_name, "summarization") == 10


@pytest.mark.parametrize(
    ("model_name", "category", "expected"),
    [("GPT-4o-mini", "open_domain", 50), ("GPT-4o", "temporal", 40), ("Llama3.2-3b", "temporal", 20)],
)
def test_k_of_the_category_reaches_retrieval(model_name, category, expected):
    """§4.2 Implementation Details "adjusting this parameter for specific categories": more notes than k are stored."""
    from amem.settings.config import retrieval_k

    memory = build_memory(expected + 1)
    k = retrieval_k(model_name, category)

    assert len(memory.retrieve("diary entry", k=k)) == expected
    assert len(memory.answer("diary entry", k=k).retrieved) == expected


def test_constants_are_table_8():
    """The constants hold the table: its six models, five categories each, and nothing more.

    Appendix A.5 "All hyperparameter k values are presented in Table 8"
    Table 8 "Selection of k values in retriever across specific categories and model choices"
    """
    from amem.settings.config import RETRIEVAL_K

    stored = {model: dict(row) for model, row in RETRIEVAL_K.items()}

    assert stored == {model: dict(zip(CATEGORIES, row, strict=True)) for model, row in TABLE_8.items()}


def test_models_kept_at_ten():
    """Appendix A.5 "we maintain this value without further tuning": rows of Table 8 with only 10."""
    from amem.settings.config import retrieval_k

    models = ("Qwen2.5-1.5b", "Llama3.2-1b")

    assert {retrieval_k(model, category) for model in models for category in CATEGORIES} == {10}


@pytest.mark.parametrize(("model_name", "category", "expected"), [cell for cell in CELLS if cell[2] > 10])
def test_raised_k(model_name, category, expected):
    """The cells of Table 8 above the general value.

    Table 8 "GPT-4o-mini & 40 & 40 & 50 & 50 & 40"
    Table 8 "GPT-4o & 40 & 40 & 50 & 50 & 40"
    Table 8 "Qwen2.5-3b & 10 & 10 & 50 & 10 & 10"
    Table 8 "Llama3.2-3b & 10 & 20 & 10 & 10 & 10"
    """
    from amem.settings.config import retrieval_k

    assert retrieval_k(model_name, category) == expected


@pytest.mark.parametrize(("model_name", "category"), [cell[:2] for cell in CELLS if cell[2] == 10])
def test_k_10(model_name, category):
    """The cells of Table 8 that print the general value, also in rows with a larger k.

    Table 8 "Qwen2.5-1.5b & 10 & 10 & 10 & 10 & 10"
    Table 8 "Qwen2.5-3b & 10 & 10 & 50 & 10 & 10"
    Table 8 "Llama3.2-1b & 10 & 10 & 10 & 10 & 10"
    Table 8 "Llama3.2-3b & 10 & 20 & 10 & 10 & 10"
    """
    from amem.settings.config import RETRIEVAL_K, retrieval_k

    assert retrieval_k(model_name, category) == 10
    assert RETRIEVAL_K[model_name][category] == 10
