"""Similarity, the neighbours of a new note and the notes of a query (Figure 2, Eq. 4, 5, 9, 10)."""

import math
from itertools import pairwise

import numpy as np
import pytest
from helpers_overlap_p2 import World, cos_deg, names_of
from hypothesis import assume, given, settings
from hypothesis import strategies as st

VECTOR = st.lists(st.integers(min_value=-9, max_value=9), min_size=3, max_size=3)
VECTORS = st.lists(VECTOR, min_size=1, max_size=12)
# Added in this order; the angle is the distance to "query" and to "new", both at 0 degrees.
TWELVE = {"a": 35, "b": 5, "c": 60, "d": 20, "e": 50, "f": 10, "g": 45, "h": 25, "i": 55, "j": 15, "k": 40, "l": 30}
NEAREST_FIRST = sorted(TWELVE, key=TWELVE.__getitem__)


def cosine(left, right):
    norms = math.hypot(*left) * math.hypot(*right)
    return sum(x * y for x, y in zip(left, right, strict=True)) / norms if norms else 0.0


def fill_index(vectors):
    from amem.notes.similarity import VectorIndex

    index = VectorIndex()
    for vector in vectors:
        index.append(np.array(vector, dtype=np.float32))
    return index


def search_both(query, vectors, k):
    """The hits of the function and of the index, which answer the same question."""
    from amem.notes.similarity import rank_by_similarity

    return rank_by_similarity(query, vectors, k), fill_index(vectors).search(query, k)


@pytest.mark.parametrize(("k", "positions"), [(1, [2]), (2, [2, 0]), (3, [2, 0, 1]), (4, [2, 0, 1])])
def test_top_k_are_selected(k, positions):
    """Figure 2 "Top-k …": the k best of three, all of them when k is larger."""
    for hits in search_both([1, 0], [[1, 1], [0, 1], [3, 0]], k):
        assert [hit.position for hit in hits] == positions
        assert [hit.similarity for hit in hits] == pytest.approx([1, math.sqrt(0.5), 0][:k], abs=1e-6)


@pytest.mark.parametrize("k", [0, -1])
def test_no_rank_below_one(k):
    """Figure 2 "Top-k …": no note has rank 0 or less; refusing such a k is fine too."""
    from amem.notes.similarity import rank_by_similarity

    try:
        hits = rank_by_similarity([1, 0], [[1, 0], [0, 1]], k)
    except ValueError:
        hits = []
    assert hits == []


def test_nothing_to_select_from():
    """Figure 2 "Top-k …": an empty memory gives an empty selection."""
    assert search_both([1, 0], [], 3) == ([], [])


@pytest.mark.parametrize("step", ["link", "evolution"])
def test_neighbors_come_first_to_kth(step):
    """Decided: 10 neighbours by default, shown from the 1st to the k-th."""
    world = World({**TWELVE, "new": 0})
    world.add_all([*TWELVE, "new"])
    assert world.shown_neighbors("new", step) == NEAREST_FIRST[:10]


def test_neighbor_count_is_not_the_k_of_a_query():
    """Decided: the k of a new note is separate from the k of a query."""
    world = World({**TWELVE, "new": 0, "query": 0}, neighbor_count=2)
    world.add_all([*TWELVE, "new"])
    assert world.shown_neighbors("new") == NEAREST_FIRST[:2]
    assert names_of(world.retrieve("query", k=5)) == ["new", *NEAREST_FIRST[:4]]
    assert len(world.retrieve("query")) == 10


@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        ([1, 0], [1, 0], 1.0),
        ([3, 4], [4, 3], 24 / 25),
        ([1, 0], [0, 2], 0.0),
        ([1, 2], [-2, -4], -1.0),
        ([5], [2], 1.0),
        ([1, 1, 1, 1], [1, 0, 0, 0], 0.5),
        ([0, 0], [1, 2], 0.0),
        ([1, 2], [0, 0], 0.0),
        ([0, 0], [0, 0], 0.0),
    ],
)
def test_cosine_values(left, right, expected):
    """Decided: the similarity with a vector of length zero is 0."""
    from amem.notes.similarity import cosine_similarity

    assert cosine_similarity(left, right) == pytest.approx(expected, abs=1e-6)


@settings(deadline=None)
@given(left=VECTOR, right=VECTOR, scale=st.integers(min_value=1, max_value=50))
def test_cosine(left, right, scale):
    """our decision, and Eq. 4: symmetric, free of length, within [-1, 1]."""
    from amem.notes.similarity import cosine_similarity

    value = cosine_similarity(left, right)
    assert value == pytest.approx(cosine(left, right), abs=1e-5)
    assert value == pytest.approx(cosine_similarity(right, left), abs=1e-5)
    assert value == pytest.approx(cosine_similarity([scale * x for x in left], right), abs=1e-5)
    assert abs(value) <= 1 + 1e-6


@pytest.mark.parametrize("nearest", ["first", "middle", "last"])
def test_every_existing_note_is_compared(nearest):
    """The near note is found wherever it is stored."""
    # "For each existing memory note mj"
    names = ["first", "middle", "last"]
    world = World({**{name: 5 if name == nearest else 80 for name in names}, "new": 0}, neighbor_count=1)
    world.add_all([*names, "new"])
    assert world.shown_neighbors("new") == [nearest]


def test_equal_neighbors_keep_stored_order():
    """Decided: the note stored first comes first."""
    world = World({"far": 70, "one": 20, "two": 20, "three": 20, "new": 0}, neighbor_count=2)
    world.add_all(["far", "one", "two", "three", "new"])
    assert world.shown_neighbors("new") == ["one", "two"]


@pytest.mark.parametrize(
    ("neighbor_count", "expected"), [(1, ["b"]), (2, ["b", "c"]), (3, ["b", "c", "a"]), (4, ["b", "c", "a"])]
)
def test_k_nearest_notes_are_neighbors(neighbor_count, expected):
    """Decided: rank <= k among the existing notes, never the new note itself."""
    world = World({"a": 50, "b": 10, "c": 30, "new": 0}, neighbor_count=neighbor_count)
    world.add_all(["a", "b", "c", "new"])
    assert world.shown_neighbors("new") == expected


def test_first_note_has_no_neighbors():
    """Decided: with M empty the set of neighbours is empty and the note is stored."""
    world = World({"new": 0})
    note = world.add("new")
    assert world.shown_neighbors("new") == []
    assert note.links == ()
    assert [stored.id for stored in world.memory.notes] == [note.id]


@settings(deadline=None)
@given(query=VECTOR, vectors=VECTORS, k=st.integers(min_value=1, max_value=14))
def test_nothing_left_out_is_nearer(query, vectors, k):
    """Eq. 5: min(k, |M|) different notes, best first, none better among the rest."""
    # "identifies the top-k most relevant memories"
    for hits in search_both(query, vectors, k):
        chosen = [hit.position for hit in hits]
        values = [cosine(query, vectors[position]) for position in chosen]
        rest = [cosine(query, vector) for position, vector in enumerate(vectors) if position not in chosen]
        assert len(set(chosen)) == len(chosen) == min(k, len(vectors))
        assert all(left >= right - 1e-5 for left, right in pairwise(values))
        assert max(rest, default=-1.0) <= values[-1] + 1e-5


def test_every_note_gets_its_similarity():
    """Each hit carries the cosine of query and note, negative ones too."""
    # "similarity scores between the query embedding and all existing memory"
    angles = {"a": 120, "b": 30, "c": 90, "d": 180}
    world = World({**angles, "query": 0})
    world.add_all(angles)
    hits = world.retrieve("query", k=4)
    assert names_of(hits) == ["b", "c", "a", "d"]
    assert [hit.similarity for hit in hits] == pytest.approx([cos_deg(x) for x in (30, 90, 120, 180)], abs=1e-6)


@pytest.mark.parametrize(
    ("angles", "expected"),
    [
        ({"a": 40, "b": 10, "c": 40, "query": 0}, ["b", "a", "c"]),
        ({"a": 120, "b": None, "c": 60, "query": 0}, ["c", "b", "a"]),
        ({"a": 40, "b": 10, "c": 70, "query": None}, ["a", "b", "c"]),
    ],
    ids=["equal", "zero-note", "zero-query"],
)
def test_ties_and_zero_vectors(angles, expected):
    """Decided: stored first comes first; a zero vector has similarity 0."""
    world = World(angles)
    world.add_all(["a", "b", "c"])
    hits = world.retrieve("query", k=3)
    assert names_of(hits) == expected
    for hit, name in zip(hits, expected, strict=True):
        is_zero = angles[name] is None or angles["query"] is None
        assert hit.similarity == pytest.approx(0 if is_zero else cos_deg(angles[name]), abs=1e-6)


@settings(deadline=None)
@given(query=VECTOR, vectors=VECTORS, scale=st.integers(min_value=1, max_value=50))
def test_similarity_of_all_notes(query, vectors, scale):
    """Decided: every note is scored by Eq. 9 and the length of the query is irrelevant."""
    for hits in search_both([scale * x for x in query], vectors, len(vectors)):
        found = {hit.position: hit.similarity for hit in hits}
        assert found == pytest.approx({i: cosine(query, vector) for i, vector in enumerate(vectors)}, abs=1e-5)


@settings(deadline=None)
@given(vectors=VECTORS, vector=VECTOR, query=VECTOR, data=st.data())
def test_replaced_vector_is_used(vectors, vector, query, data):
    """Decided: the scores follow the vector that is stored now."""
    assume(any(query))
    position = data.draw(st.integers(min_value=0, max_value=len(vectors) - 1))
    index = fill_index(vectors)
    index.replace(position, np.array(vector, dtype=np.float32))
    assert len(index) == len(vectors)
    found = {hit.position: hit.similarity for hit in index.search(query, len(vectors))}
    assert found[position] == pytest.approx(cosine(query, vector), abs=1e-5)


@pytest.mark.parametrize(("options", "count"), [({"k": 1}, 1), ({"k": 11}, 11), ({"k": 12}, 12), ({"k": 13}, 12)])
def test_k_most_similar_notes(options, count):
    """Decided: exactly the k most similar notes when no note is linked."""
    world = World({**TWELVE, "query": 0})
    world.add_all(TWELVE)
    hits = world.retrieve("query", **options)
    assert names_of(hits) == NEAREST_FIRST[:count]
    assert not any(hit.is_linked for hit in hits)


def test_empty_memory():
    """Decided: no note, no result."""
    assert World({"query": 0}).retrieve("query", k=3) == ()


def test_linked_notes_follow():
    """Decided: one hop, each note once, in the order of the notes that bring them."""
    angles = {"near": 60, "far": 70, "hop": 80, "top": 5, "second": 10, "query": 0}
    world = World(angles)
    world.add_all(["near", "far"])
    world.add("hop", links=["far"])
    world.add("top", links=["far"])
    world.add("second", links=["near", "far", "top"])
    expected = ["top", "second", "far", "near"]
    hits = world.retrieve("query", k=2)
    assert names_of(hits) == expected
    assert [hit.is_linked for hit in hits] == [False, False, True, True]
    assert [hit.similarity for hit in hits] == pytest.approx([cos_deg(angles[x]) for x in expected], abs=1e-6)
    answer = world.memory.answer("zqmqueryzz ?", k=2)
    assert answer.text == "photography"
    assert names_of(answer.retrieved) == expected


@settings(deadline=None)
@given(
    angles=st.lists(st.integers(min_value=0, max_value=17), min_size=1, max_size=6, unique=True),
    k=st.integers(min_value=1, max_value=7),
)
def test_rank_at_most_k(angles, k):
    """Decided: without links the result is {m : rank(s) <= k}, best first."""
    placed = {f"n{angle}": 10 * angle for angle in angles}
    world = World({**placed, "query": 0})
    world.add_all(placed)
    assert names_of(world.retrieve("query", k=k)) == [f"n{angle}" for angle in sorted(angles)[:k]]
