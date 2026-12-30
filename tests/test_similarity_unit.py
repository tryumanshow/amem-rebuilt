import numpy as np
import pytest

from amem.notes.similarity import VectorIndex, cosine_similarity, rank_by_similarity


def test_order_ties_and_k() -> None:
    hits = rank_by_similarity([1.0, 0.0], [[0.0, 1.0], [2.0, 0.0], [3.0, 0.0], [-1.0, 0.0]], 3)
    assert [hit.position for hit in hits] == [1, 2, 0]
    assert [hit.similarity for hit in hits] == pytest.approx([1.0, 1.0, 0.0])
    assert len(rank_by_similarity([1.0, 0.0], [[1.0, 1.0]], 5)) == 1
    assert rank_by_similarity([1.0], [], 5) == []


def test_equal_similarities_keep_the_order_of_the_vectors() -> None:
    random = np.random.default_rng(3)
    query, vector = random.normal(size=33), random.normal(size=33)
    index = VectorIndex()
    for factor in (2, 1, 4, 0.5, 1, 8, 1):  # powers of two change no digit of a number
        index.append(vector.astype(np.float32) * np.float32(factor))
    assert [hit.position for hit in index.search(query, 5)] == [0, 1, 2, 3, 4]
    ranked = rank_by_similarity(query, [vector * factor for factor in (2, 1, 4)], 3)
    assert [hit.position for hit in ranked] == [0, 1, 2]


def test_zero_and_huge_vectors() -> None:
    assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
    assert cosine_similarity([1e300, 1e300], [1e-300, 1e-300]) == pytest.approx(1.0)
    assert cosine_similarity([3.0, 4.0], [4.0, 3.0]) == pytest.approx(24 / 25)


def test_index_agrees_with_full_ranking_after_replace() -> None:
    random = np.random.default_rng(3)
    vectors = random.normal(size=(200, 16)).astype(np.float32)
    index = VectorIndex()
    for vector in vectors:
        index.append(vector)
    vectors[17] = random.normal(size=16).astype(np.float32)
    index.replace(17, vectors[17])
    query = random.normal(size=16)
    expected = [hit.position for hit in rank_by_similarity(query, list(vectors), 25)]
    assert [hit.position for hit in index.search(query, 25)] == expected
    assert len(index) == 200


def test_prod_validation_vectors() -> None:
    with pytest.raises(ValueError, match="query"):
        rank_by_similarity([float("nan")], [[1.0]], 1)
    with pytest.raises(ValueError, match="vectors"):
        rank_by_similarity([1.0], [[1.0, 2.0]], 1)
    with pytest.raises(ValueError, match="k "):
        rank_by_similarity([1.0], [[1.0]], 0)
    index = VectorIndex()
    index.append(np.ones(2, dtype=np.float32))
    with pytest.raises(ValueError, match="vector"):
        index.append(np.ones(3, dtype=np.float32))
    with pytest.raises(ValueError, match="position"):
        index.replace(1, np.ones(2, dtype=np.float32))


def test_close_similarities_keep_their_order() -> None:
    index = VectorIndex()
    index.append(np.array([1.0, 0.0005], dtype=np.float32))
    index.append(np.array([1.0, 0.0], dtype=np.float32))
    assert [hit.position for hit in index.search([1.0, 0.0], 1)] == [1]


def test_order_agrees_with_exact_arithmetic() -> None:
    generator = np.random.default_rng(3)
    query = generator.normal(size=8).astype(np.float32)
    vectors = [(query + generator.normal(scale=1e-4, size=8)).astype(np.float32) for _ in range(200)]
    index = VectorIndex()
    for vector in vectors:
        index.append(vector)
    exact = [cosine_similarity(query, vector) for vector in vectors]
    expected = sorted(range(200), key=lambda position: -exact[position])[:20]
    assert [hit.position for hit in index.search(query, 20)] == expected
