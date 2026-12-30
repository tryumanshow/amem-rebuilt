def test_top_one_uses_unrounded_cosine_rank():
    import numpy as np
    from amem.notes.similarity import VectorIndex

    query = np.array([1.0, 0.0], dtype=np.float32)
    index = VectorIndex()
    index.append(np.array([1.0, 0.0005], dtype=np.float32))
    index.append(query)
    assert [hit.position for hit in index.search(query, 1)] == [1]
