def test_distinct_near_scores_keep_true_rank():
    import numpy as np
    from amem.notes.similarity import VectorIndex

    query = np.array([1.0, 0.0], dtype=np.float32)
    less_similar = np.array([1.0, 0.0005], dtype=np.float32)
    index = VectorIndex()
    index.append(less_similar)
    index.append(query)
    assert index.search(query, 1)[0].position == 1
