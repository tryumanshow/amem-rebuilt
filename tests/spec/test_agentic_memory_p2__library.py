"""Spec of the library form: documented public names and a README example that runs."""

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

PROVIDERS = ("OpenAIModel", "LiteLLMModel", "SentenceEncoder", "WordNetLexicon")


def package_dir():
    import amem

    return Path(amem.__file__).resolve().parent


def public_definitions():
    """Yield (place, node) for every public class and function and every public method."""
    for path in sorted(package_dir().rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = set()
        for node in tree.body:
            if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "__all__":
                names = set(ast.literal_eval(node.value))
        for node in tree.body:
            if getattr(node, "name", None) not in names:
                continue
            place = f"{path.name}:{node.name}"
            yield place, node
            if isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and (item.name == "__init__" or not item.name.startswith("_")):
                        yield f"{place}.{item.name}", item


def test_every_public_name_has_a_docstring():
    """form:library "Every public name has a docstring"."""
    found = dict(public_definitions())
    assert "agentic_memory.py:AgenticMemory.add" in found
    missing = [
        place for place, node in found.items() if not place.endswith(".__init__") and not ast.get_docstring(node)
    ]
    assert missing == []


def test_every_public_signature_is_annotated():
    """form:library "docstring and type annotations"."""
    found = dict(public_definitions())
    assert "agentic_memory.py:AgenticMemory.answer" in found
    missing = []
    for place, node in found.items():
        if not isinstance(node, ast.FunctionDef):
            continue
        spec = node.args
        extra = [arg for arg in (spec.vararg, spec.kwarg) if arg]
        arguments = [*spec.posonlyargs, *spec.args, *spec.kwonlyargs, *extra]
        bare = [a.arg for a in arguments if a.annotation is None and a.arg not in ("self", "cls")]
        if bare or node.returns is None:
            missing.append((place, bare))
    assert missing == []


def test_the_readme_example_runs(tmp_path):
    """form:library "main entry points with a short runnable example", without a network."""
    source = package_dir().parent
    readme = (source.parent / "README.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^```(?:python|py)\n(.*?)^```", readme, flags=re.DOTALL | re.MULTILINE)
    code = "\n".join(b for b in blocks if not any(name in b for name in PROVIDERS))
    for entry in ("AgenticMemory(", ".add(", ".answer("):
        assert entry in code
    script = tmp_path / "example.py"
    script.write_text(code, encoding="utf-8")
    out = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        env=os.environ | {"PYTHONPATH": str(source)},
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert out.returncode == 0, out.stderr
