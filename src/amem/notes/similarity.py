"""Cosine similarity and the exact search for the k most similar vectors (Eq. 4, 5, 9 and 10)."""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike, NDArray

from amem.notes._checks import check_count

__all__ = ["RankedVector", "VectorIndex", "cosine_similarity", "rank_by_similarity"]


class RankedVector(NamedTuple):
    """One hit of a search.

    Attributes:
        position: Position of the vector, counted from 0.
        similarity: Its cosine similarity with the query.
    """

    position: int
    similarity: float


def _to_unit(argument_name: str, vector: ArrayLike) -> NDArray[np.float64]:
    """Check a vector and scale it to length 1; a vector of length zero stays as it is."""
    try:
        numbers = np.asarray(vector)
    except ValueError as error:
        raise ValueError(f"{argument_name} must be a one-dimensional vector") from error
    if numbers.dtype.kind not in "iuf":
        raise TypeError(f"{argument_name} must hold numbers")
    if numbers.ndim != 1 or numbers.size == 0:
        raise ValueError(f"{argument_name} must be a one-dimensional vector that is not empty")
    unit = numbers.astype(np.float64)
    if not np.isfinite(unit).all():
        raise ValueError(f"{argument_name} must hold finite numbers")
    largest = np.abs(unit).max()
    # Our choice: a vector of length zero is similar to nothing (0), because the formula would divide by zero.
    if largest == 0:
        return unit
    unit /= largest  # keeps the squares below inside the range of a double
    return unit / np.linalg.norm(unit)


def _select_best(units: NDArray[np.float64], query_unit: NDArray[np.float64], k: int) -> list[RankedVector]:
    """The k rows most similar to the query, equally similar ones in the order of their positions."""
    # Unlike `@`, einsum treats every row alike, so that equal rows get exactly equal similarities.
    similarities = np.einsum("ij,j->i", units, query_unit)
    candidates = np.arange(len(similarities))
    if k < len(similarities):
        smallest_kept = np.partition(similarities, len(similarities) - k)[len(similarities) - k]
        candidates = np.flatnonzero(similarities >= smallest_kept)
    # Our choice: of equally similar notes the older comes first, so that a search always gives the same order. The
    # paper does not say.
    order = candidates[np.argsort(-similarities[candidates], kind="stable")][:k]
    return [RankedVector(int(position), float(np.clip(similarities[position], -1.0, 1.0))) for position in order]


def cosine_similarity(left: ArrayLike, right: ArrayLike) -> float:
    """Cosine of the angle between two vectors.

    Args:
        left: First vector.
        right: Second vector, of the same length.

    Returns:
        The similarity from -1 to 1; 0 if either vector has length zero.

    Raises:
        ValueError: If a vector is not one-dimensional and finite, or the lengths differ.
    """
    left_unit = _to_unit("left", left)
    right_unit = _to_unit("right", right)
    if len(left_unit) != len(right_unit):
        raise ValueError(f"left and right must have one length, not {len(left_unit)} and {len(right_unit)}")
    return float(np.clip(left_unit @ right_unit, -1.0, 1.0))


def rank_by_similarity(query: ArrayLike, vectors: Sequence[ArrayLike], k: int) -> list[RankedVector]:
    """The k vectors most similar to a query.

    Args:
        query: Query vector.
        vectors: Vectors to search.
        k: How many to return; all of them if there are fewer.

    Returns:
        The hits, most similar first; of equally similar ones the earlier first.

    Raises:
        TypeError: If `k` is not a whole number.
        ValueError: If `k` is below 1 or a vector has the wrong form.
    """
    query_unit = _to_unit("query", query)
    check_count("k", k)
    if isinstance(vectors, str) or not isinstance(vectors, Sequence | np.ndarray):
        raise TypeError(f"vectors must be a sequence of vectors, not {type(vectors).__name__}")
    units = [_to_unit("vectors", vector) for vector in vectors]
    if not units:
        return []
    if any(len(unit) != len(query_unit) for unit in units):
        raise ValueError(f"vectors must all have the length of the query, {len(query_unit)}")
    return _select_best(np.stack(units), query_unit, k)


class VectorIndex:
    """Vectors of length 1 in a growing array, searched exactly."""

    def __init__(self) -> None:
        """Make an empty index; the first vector sets the dimension."""
        self._units: NDArray[np.float64] = np.empty((0, 0))
        self._count = 0

    def __len__(self) -> int:
        """Number of vectors."""
        return self._count

    def append(self, vector: NDArray[np.float32]) -> None:
        """Add a vector at the end.

        Args:
            vector: The vector.

        Raises:
            ValueError: If the vector is not finite, not one-dimensional or of another dimension.
        """
        unit = self._to_row(vector)
        if self._count == len(self._units):
            grown = np.empty((max(1, 2 * self._count), len(unit)))
            if self._count:
                grown[: self._count] = self._units[: self._count]
            self._units = grown
        self._units[self._count] = unit
        self._count += 1

    def replace(self, position: int, vector: NDArray[np.float32]) -> None:
        """Put another vector at a position.

        Args:
            position: Position of the vector to replace, counted from 0.
            vector: The new vector.

        Raises:
            TypeError: If `position` is not a whole number.
            ValueError: If there is no such position or the vector has the wrong form.
        """
        if isinstance(position, bool) or not isinstance(position, int):
            raise TypeError(f"position must be a whole number, not {type(position).__name__}")
        if not 0 <= position < self._count:
            raise ValueError(f"position must be from 0 to {self._count - 1}, not {position}")
        self._units[position] = self._to_row(vector)

    def search(self, query: ArrayLike, k: int) -> list[RankedVector]:
        """The k vectors most similar to a query, in the order of `rank_by_similarity`.

        Args:
            query: Query vector.
            k: How many to return at most.

        Returns:
            The hits, most similar first; none for an empty index.

        Raises:
            TypeError: If `k` is not a whole number.
            ValueError: If `k` is below 1 or the query has the wrong form.
        """
        check_count("k", k)
        query_unit = _to_unit("query", query)
        if self._count == 0:
            return []
        if len(query_unit) != self._units.shape[1]:
            raise ValueError(f"query must have the length {self._units.shape[1]}, not {len(query_unit)}")
        return _select_best(self._units[: self._count], query_unit, k)

    def _to_row(self, vector: NDArray[np.float32]) -> NDArray[np.float64]:
        """Check a vector against the dimension of the index and scale it to length 1."""
        unit = _to_unit("vector", vector)
        if self._count and len(unit) != self._units.shape[1]:
            raise ValueError(f"vector must have the length {self._units.shape[1]}, not {len(unit)}")
        return unit
