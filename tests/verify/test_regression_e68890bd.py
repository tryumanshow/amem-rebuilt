def test_public_constructors_name_the_wrong_argument():
    import re

    import numpy as np

    from amem.language.contracts import ModelRequest
    from amem.language.scripted import ScriptedModel, WordHashEncoder
    from amem.memory.agentic_memory import AgenticMemory
    from amem.metrics.overlap import rouge_l
    from amem.notes.note import Note
    from amem.stores.note_store import StoreSnapshot

    class StoreWithoutCommit:
        def load_revision(self):
            return 0

        def load_snapshot(self):
            return StoreSnapshot(0, "", ())

    def note(embedding):
        return Note(id="1", content="c", time="t", keywords=(), tags=(), context="x", embedding=embedding)

    cases = [
        ("Note with NaN", "embedding", lambda: note(np.array([float("nan"), 1.0], dtype=np.float32))),
        ("Note with an empty vector", "embedding", lambda: note(np.array([], dtype=np.float32))),
        ("Note with a ragged vector", "embedding", lambda: note([[1.0], [1.0, 2.0]])),
        ("ModelRequest without a prompt", "prompt", lambda: ModelRequest("analysis", None, (), {})),
        (
            "store without commit",
            "store",
            lambda: AgenticMemory(ScriptedModel(lambda request: "{}"), WordHashEncoder(), StoreWithoutCommit()),
        ),
        ("rouge_l with a huge beta", "beta", lambda: rouge_l("a", "a b", beta=1e200)),
    ]
    failures = []
    for label, argument, call in cases:
        try:
            call()
        except (TypeError, ValueError) as error:
            if not re.search(rf"\b{argument}\b", str(error)):
                failures.append(f"{label}: error does not name {argument}: {error}")
        except Exception as error:
            failures.append(f"{label}: {type(error).__name__}: {error}")
        else:
            failures.append(f"{label}: accepted")
    assert failures == []
