import logging

import pytest

from amem.settings.config import MemorySettings, retrieval_k


def test_table_values() -> None:
    assert retrieval_k("Llama3.2-3b", "temporal") == 20
    assert retrieval_k("Qwen2.5-3b", "open_domain") == 50
    assert retrieval_k("gpt-4o-mini", "single_hop") == 50


def test_unlisted_model_or_category_uses_ten() -> None:
    assert retrieval_k("GPT-4o", "history") == 10  # type: ignore[arg-type]
    assert retrieval_k("some-other-model", "single_hop") == 10
    assert MemorySettings().neighbor_count == 10


def test_unlisted_model_is_named_in_a_warning(caplog: pytest.LogCaptureFixture) -> None:
    retrieval_k("GPT-4o", "temporal")
    assert caplog.records == []
    retrieval_k("gpt-4o-2030-01-01", "temporal")
    assert [record.levelno for record in caplog.records] == [logging.WARNING]
    assert "gpt-4o-2030-01-01" in caplog.text


def test_prod_validation_settings() -> None:
    with pytest.raises(TypeError, match="model_name"):
        retrieval_k(4, "temporal")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="category"):
        retrieval_k("GPT-4o", 3)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="variant"):
        MemorySettings(variant="none")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="neighbor_count"):
        MemorySettings(neighbor_count=True)
    with pytest.raises(ValueError, match="neighbor_count"):
        MemorySettings(neighbor_count=0)
