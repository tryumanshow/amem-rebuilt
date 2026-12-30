def test_exported_value_is_annotated():
    from amem.demo import conversation

    assert "REFERENCE" in conversation.__annotations__
