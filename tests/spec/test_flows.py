"""Flows from the settings and the prompts through the memory to the answer scores."""

import math

import pytest
from helpers_flows import (
    EMIL,
    EMIL_ANALYSIS,
    EMIL_TIME,
    NORA,
    NORA_ANALYSIS,
    NORA_TIME,
    NO_EVOLUTION,
    QUESTION,
    Conversation,
    PlainLexicon,
    RankEncoder,
    WordCountEncoder,
    contents,
    cosine,
    interaction,
    make_memory,
)


@pytest.mark.parametrize("beyond", [0, 1], ids=["rank_k", "rank_k_plus_1"])
@pytest.mark.parametrize(
    ("model_name", "category", "k"),
    [
        ("GPT-4o-mini", "multi_hop", 40),
        ("GPT-4o", "single_hop", 50),
        ("Qwen2.5-3b", "open_domain", 50),
        ("Llama3.2-3b", "temporal", 20),
        ("a model outside the table", "adversarial", 10),
    ],
)
def test_flow_config_overlap_k_of_table_8_decides_the_score(model_name, category, k, beyond):
    """ "Selection of k values in retriever" (Table 8), 10 elsewhere (our decision).

    The fact sits at rank k or just behind it. The k of a question is not the number of
    neighbours of a new note (our decision).
    """
    from amem.metrics.overlap import bleu_1, f1_score, rouge_l
    from amem.settings.config import RETRIEVAL_K, retrieval_k

    def squash(name):
        return "".join(filter(str.isalnum, name.lower()))

    # The spelling of the model names is not fixed by the interface.
    listed = next((name for name in RETRIEVAL_K if squash(name) == squash(model_name)), model_name)
    chosen = retrieval_k(listed, category)
    assert chosen == k

    fact = interaction(k + beyond)
    script = Conversation(answer=lambda prompt: "photography" if fact in prompt else "music")
    memory = make_memory(script, RankEncoder(), "full", neighbors=3)
    for rank in range(k + 2, 0, -1):
        script.add(memory, interaction(rank))
    (link_prompt,) = script.prompts("link", interaction(1))
    assert set(script.shown(link_prompt)) - {interaction(1)} == {interaction(r) for r in (2, 3, 4)}

    answer = memory.answer(QUESTION, k=chosen)

    assert contents(answer.retrieved) == [interaction(rank) for rank in range(1, k + 1)]
    assert not any(hit.is_linked for hit in answer.retrieved)
    similarities = [hit.similarity for hit in answer.retrieved]
    assert similarities == pytest.approx([math.cos(0.01 * r) for r in range(1, k + 1)], abs=1e-5)
    (prompt,) = script.prompts("answer")
    assert set(script.shown(prompt)) == set(contents(answer.retrieved))
    expected = 0.0 if beyond else 1.0
    for score in (f1_score, bleu_1, rouge_l):
        assert score(answer.text, "photography") == pytest.approx(expected)


@pytest.mark.parametrize(
    ("variant", "neighbors", "reached"),
    [
        ("full", 11, True),
        ("full", 10, False),
        ("without_evolution", 11, True),
        ("without_links_and_evolution", 11, False),
    ],
)
def test_flow_config_meteor_link_brings_the_fact(variant, neighbors, reached):
    """ "similar memories that are linked within the same box are also automatically accessed".

    The fact is at rank 12 and linked to rank 1. Linked notes follow the k nearest and are not
    counted in k (our decision); a link to a note that was not shown is dropped (our decision).
    """
    from amem.metrics.meteor import meteor

    first, fact = interaction(1), interaction(12)
    script = Conversation(
        answer=lambda prompt: "taking pictures" if fact in prompt else "music",
        links={first: [fact]},
    )
    memory = make_memory(script, RankEncoder(), variant, neighbors)
    for rank in range(12, 0, -1):
        script.add(memory, interaction(rank))

    answer = memory.answer(QUESTION, k=10)

    nearest = [interaction(rank) for rank in range(1, 11)]
    assert contents(answer.retrieved) == nearest + [fact] * reached
    assert [hit.is_linked for hit in answer.retrieved] == [False] * 10 + [True] * reached
    links = {note.content: note.links for note in memory.notes}
    assert links[first] == ((script.ids[fact],) if reached else ())
    assert links[fact] == ((script.ids[first],) if reached else ())
    steps = {step for step, _, _ in script.asked}
    assert ("link" in steps) == (variant != "without_links_and_evolution")
    assert ("evolution" in steps) == (variant == "full")
    # P = R = 1 by the synonym, one chunk of two words: 1 - 0.5 * (1 / 2) ** 3
    score = meteor(answer.text, "taking photos", PlainLexicon())
    assert score == pytest.approx(0.9375 if reached else 0.0)


@pytest.mark.parametrize(("variant", "evolves"), [("full", True), ("without_evolution", False)])
def test_flow_config_semantic_evolved_note_enters_the_top_k(variant, evolves):
    """ "The evolved memory" "replaces the original memory", with a new embedding (our decision).

    The fact is at rank 12 of 12 until the last note changes its context.
    """
    from amem.metrics.semantic import sbert_similarity

    last, fact = interaction(1), interaction(12)

    def evolve(new, shown):
        if new != last:
            return NO_EVOLUTION
        return NO_EVOLUTION | {
            "should_evolve": True,
            "actions": ["update_neighbor"],
            "new_context_neighborhood": ["a hobby found" if c == fact else "" for c in shown],
        }

    script = Conversation(
        answer=lambda prompt: "photography" if fact in prompt else "photography music",
        evolve=evolve,
    )
    memory = make_memory(script, RankEncoder(moved="a hobby found"), variant, neighbors=11)
    for rank in range(12, 0, -1):
        script.add(memory, interaction(rank))

    answer = memory.answer(QUESTION, k=10)

    if evolves:
        assert contents(answer.retrieved) == [fact, *(interaction(r) for r in range(1, 10))]
        assert answer.retrieved[0].note.context == "a hobby found"
    else:
        assert contents(answer.retrieved) == [interaction(r) for r in range(1, 11)]
    assert {n.context for n in memory.notes if n.content != fact} == {"A talk."}
    encoder = WordCountEncoder("photography", "music")
    score = sbert_similarity(answer.text, "photography", encoder)
    assert score == pytest.approx(1.0 if evolves else 1 / math.sqrt(2))


@pytest.mark.parametrize(
    ("prediction", "reference", "f1", "bleu", "rouge_2_score"),
    [
        ("He picked up photography.", "picked up photography", 6 / 7, 3 / 4, 1.0),
        ("photography", "Landscape photography", 2 / 3, math.exp(-1), 0.0),
        ("watching boats of the scenery", "boats of the local scenery", 0.8, 0.8, 0.5),
    ],
)
def test_flow_prompts_overlap_appendix_b4_example(tmp_path, prediction, reference, f1, bleu, rouge_2_score):
    """Appendix B.4 "memory context: The main topic is the speaker", stored and opened again.

    Prompt layouts: our decision. Words of the scores: our decision, beta: #12.
    """
    from amem.metrics.overlap import bleu_1, f1_score, rouge_2, rouge_l
    from amem.stores.sqlite_store import SqliteNoteStore, migrate

    path = tmp_path / "notes.db"
    migrate(path)
    encoder = WordCountEncoder("hobby", "music", "photography")
    script = Conversation(
        answer=lambda _prompt: prediction,
        analyses={EMIL: EMIL_ANALYSIS, NORA: NORA_ANALYSIS},
        links={NORA: [EMIL]},
    )
    writer = make_memory(script, encoder, "full", 10, SqliteNoteStore(path))
    script.add(writer, EMIL, EMIL_TIME)
    script.add(writer, NORA, NORA_TIME)

    (analysis,) = script.prompts("analysis", NORA)
    assert analysis.startswith("Generate a structured analysis of the following content by:")
    _, _, material = analysis.partition("Content for analysis:")
    assert NORA_TIME in material
    assert NORA in material
    (link,) = script.prompts("link", NORA)
    (evolution,) = script.prompts("evolution", NORA)
    for prompt in (link, evolution):
        assert NORA_ANALYSIS["context"] in prompt
        assert NORA in prompt
        assert "scenery" in prompt.partition("keywords:")[2].partition("The nearest")[0]
        neighbors = prompt.partition("The nearest neighbors memories:")[2]
        assert EMIL in neighbors
        assert script.ids[EMIL] in neighbors
    assert "suggested_connections" in link
    assert "new_keywords_neighborhood" in evolution

    reader = make_memory(script, encoder, "full", 10, SqliteNoteStore(path))
    answer = reader.answer(QUESTION, k=2)

    # Both are among the k nearest, so the link between them adds nothing.
    assert contents(answer.retrieved) == [NORA, EMIL]
    assert [hit.is_linked for hit in answer.retrieved] == [False, False]
    assert answer.retrieved[0].note.links == (script.ids[EMIL],)
    (prompt,) = script.prompts("answer")
    prompt = prompt.replace("’", "'")
    places = [
        prompt.index(line)
        for line in (
            f"talk start time:{NORA_TIME}",
            f"memory content: {NORA}",
            f"memory context: {NORA_ANALYSIS['context']}",
            f"memory keywords: {NORA_ANALYSIS['keywords']}",
            f"memory tags: {NORA_ANALYSIS['tags']}",
            f"talk start time:{EMIL_TIME}",
            f"memory content: {EMIL}",
        )
    ]
    assert places == sorted(places)
    assert prompt.rindex(QUESTION) > places[-1]
    assert answer.text == prediction
    assert f1_score(answer.text, reference) == pytest.approx(f1)
    assert bleu_1(answer.text, reference) == pytest.approx(bleu)
    assert rouge_l(answer.text, reference) == pytest.approx(f1)
    assert rouge_2(answer.text, reference) == pytest.approx(rouge_2_score)


def test_flow_prompts_meteor_next_prompts_show_the_evolved_note():
    """ "determines whether to update its context, keywords, and tags", for each neighbour.

    Entry j belongs to the j-th neighbour shown, an empty entry keeps the note, a surplus one is
    ignored (our decision); the keywords come in the added field (our decision).
    """
    from amem.metrics.meteor import meteor

    third, fourth = "Speaker Emil says : Show me one!", "Speaker Nora says : Here it is."
    before = {"keywords": ["boats"], "context": "An old greeting.", "tags": ["smalltalk"]}

    def evolve(new, shown):
        if new != third:
            return NO_EVOLUTION
        assert sorted(shown) == sorted([EMIL, NORA])
        update = [content == NORA for content in shown]
        return NO_EVOLUTION | {
            "should_evolve": True,
            "actions": ["update_neighbor"],
            "new_context_neighborhood": [
                *(NORA_ANALYSIS["context"] if u else "" for u in update),
                "surplus context",
            ],
            "new_tags_neighborhood": [
                *(NORA_ANALYSIS["tags"] if u else [] for u in update),
                ["surplus"],
            ],
            "new_keywords_neighborhood": [
                *(NORA_ANALYSIS["keywords"] if u else [] for u in update),
                ["surplus"],
            ],
        }

    script = Conversation(
        answer=lambda prompt: "photos of scenery" if NORA_ANALYSIS["context"] in prompt else "no idea",
        analyses={EMIL: EMIL_ANALYSIS, NORA: before},
        evolve=evolve,
    )
    encoder = WordCountEncoder("hobby", "music", "photography")
    memory = make_memory(script, encoder, "full", neighbors=10)
    for content in (EMIL, NORA, third, fourth):
        script.add(memory, content)

    fields = {n.content: (list(n.keywords), n.context, list(n.tags)) for n in memory.notes}
    assert fields[NORA] == tuple(NORA_ANALYSIS[key] for key in ("keywords", "context", "tags"))
    assert fields[EMIL] == tuple(EMIL_ANALYSIS[key] for key in ("keywords", "context", "tags"))
    assert fields[third] == (["talk"], "A talk.", ["chat"])
    assert before["context"] in script.prompts("link", third)[0]

    answer = memory.answer(QUESTION, k=1)

    assert contents(answer.retrieved) == [NORA]
    later = [
        *script.prompts("link", fourth),
        *script.prompts("evolution", fourth),
        *script.prompts("answer"),
    ]
    assert len(later) == 3
    for prompt in later:
        assert NORA_ANALYSIS["context"] in prompt
        assert before["context"] not in prompt
        assert "surplus" not in prompt
    # P = 2/3, R = 1, two chunks of two matched words
    f_mean = 10 * (2 / 3) / (1 + 9 * (2 / 3))
    score = meteor(answer.text, "scenery photos", PlainLexicon())
    assert score == pytest.approx(f_mean * 0.5)


@pytest.mark.parametrize(
    ("should_evolve", "actions", "changes"),
    [
        (True, ["strengthen"], True),
        (True, ["strengthen", "merge", "prune"], True),
        (True, ["merge", "prune"], False),
        (True, ["update_neighbor"], False),
        (False, ["strengthen"], False),
    ],
)
def test_flow_prompts_semantic_strengthen_reaches_the_answer(should_evolve, actions, changes):
    """ "which memory should it be connected to? Can you give the updated tags of this memory?"

    Only strengthen changes the new note (our decision), which is then embedded again
    (our decision). Without it both notes tie at 0 and the older comes first (our decision).
    """
    from amem.metrics.semantic import sbert_similarity
    from amem.notes.note import embedding_text

    plain = {"keywords": ["scenery"], "context": "A greeting.", "tags": ["conversation"]}
    encoder = WordCountEncoder("hobby", "music", "photography")
    script = Conversation(
        answer=lambda prompt: "photography" if NORA in prompt else "music",
        analyses={EMIL: EMIL_ANALYSIS, NORA: plain},
        evolve=lambda _new, shown: (
            NO_EVOLUTION
            | {
                "should_evolve": should_evolve,
                "actions": actions,
                "suggested_connections": [script.ids[content] for content in shown],
                "tags_to_update": NORA_ANALYSIS["tags"],
            }
        ),
    )
    memory = make_memory(script, encoder, "full", neighbors=10)
    script.add(memory, EMIL, EMIL_TIME)
    script.add(memory, NORA, NORA_TIME)

    stored = {note.content: note for note in memory.notes}
    nora = stored[NORA]
    tags = NORA_ANALYSIS["tags"] if changes else plain["tags"]
    assert list(nora.tags) == tags
    assert nora.links == ((script.ids[EMIL],) if changes else ())
    assert stored[EMIL].links == ((script.ids[NORA],) if changes else ())
    text = embedding_text(NORA, plain["keywords"], tags, plain["context"])
    assert cosine(nora.embedding, encoder.encode([text])[0]) == pytest.approx(1.0)

    answer = memory.answer(QUESTION, k=1)

    assert contents(answer.retrieved) == ([NORA, EMIL] if changes else [EMIL])
    assert [hit.is_linked for hit in answer.retrieved] == ([False, True] if changes else [False])
    top = answer.retrieved[0]
    expected = cosine(encoder.encode([QUESTION])[0], top.note.embedding)
    assert top.similarity == pytest.approx(expected, abs=1e-6)
    assert memory.usage.calls == len(script.asked)
    score = sbert_similarity(answer.text, "photography", encoder)
    assert score == pytest.approx(1.0 if changes else 0.0)
