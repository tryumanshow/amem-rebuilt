"""Install the built wheel, with the versions of the lock file, into an empty environment."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SMOKE = """
import json, pathlib, sys
import amem
from amem.language.scripted import ScriptedModel, WordHashEncoder

assert pathlib.Path(amem.__file__).is_relative_to(sys.prefix), amem.__file__
REPLIES = {
    "analysis": {"keywords": ["photography"], "context": "A hobby.", "tags": ["hobby"]},
    "link": {"suggested_connections": ["1"]},
    "evolution": {"should_evolve": False},
    "answer": {"answer": "photography"},
}
model = ScriptedModel(lambda request: json.dumps(REPLIES[request.step]))
memory = amem.AgenticMemory(model, WordHashEncoder(), amem.SqliteNoteStore(sys.argv[1]))
finished_calls = []


def call(method, *arguments, **options):
    outcome = method(*arguments, **options)
    finished_calls.append(method.__name__)
    return outcome


call(memory.add, "Nora took up photography", "Monday")
call(memory.add, "Nora won a photography prize", "Tuesday")
hits = call(memory.retrieve, "photography", k=1)
answer = call(memory.answer, "Which hobby?", k=1)
wrong = [memory.notes[0].links != ("2",), len(hits) != 2, answer.text != "photography"]
print(json.dumps({"api_calls": len(finished_calls), "failures": sum(wrong)}))
"""


def run(*command: str | Path, cwd: Path = ROOT) -> str:
    """Run a command and return what it prints; a failure ends the script."""
    done = subprocess.run([str(part) for part in command], cwd=cwd, capture_output=True, text=True, check=False)
    if done.returncode:
        sys.exit(f"{command}: {done.stderr}")
    return done.stdout


def install(folder: Path) -> tuple[Path, int]:
    """Install the built wheel into a new environment; return its Python and the number of wheels built."""
    uv = shutil.which("uv") or sys.exit("uv is not installed")
    run(uv, "build", "--wheel", "--out-dir", folder / "dist")
    run(uv, "export", "--frozen", "--no-dev", "--no-emit-project", "-o", folder / "locked.txt")
    run(uv, "venv", "--python", "3.12", folder / "venv")
    python = folder / "venv" / "bin" / "python"
    run(uv, "pip", "install", "--python", python, "-r", folder / "locked.txt")
    wheels = list((folder / "dist").glob("*.whl"))
    run(uv, "pip", "install", "--python", python, "--no-deps", *wheels)
    return python, len(wheels)


def main() -> None:
    """Print the evidence of the installation, or with `smoke` that of a short use."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        python, wheel_count = install(folder)
        if sys.argv[1:] == ["smoke"]:
            evidence = json.loads(run(python, "-c", SMOKE, folder / "memory.db", cwd=folder))
        else:
            version = run(python, "-c", "import amem, importlib.metadata as m; print(m.version('amem'))", cwd=folder)
            evidence = {"built": wheel_count, "installed": int(bool(version.strip()))}
    print("EVIDENCE " + json.dumps(evidence))
    sys.exit(1 if evidence.get("failures") else 0)


if __name__ == "__main__":
    main()
