# Contributing

## Set up

```bash
uv sync
uv run pre-commit install   # or run the four commands below by hand
```

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest -q
```

CI runs the same commands, and `bandit` and `pip-audit`.

## Where things go

| Package | Holds | May import |
|---|---|---|
| `amem.settings` | constants of the paper, settings of a memory | nothing |
| `amem.notes` | the note, the errors, the similarity search | nothing |
| `amem.language` | contracts, prompts and replies of the model steps | `notes` |
| `amem.stores` | stores of notes | `notes` |
| `amem.providers` | real models, encoders and word lists | `settings`, `notes`, `language` |
| `amem.metrics` | scores of answers | `notes`, `language` |
| `amem.memory` | the method, joined into `AgenticMemory` | `settings`, `notes`, `language`, `stores` |
| `amem.demo` | example conversations | everything |

`tests/arch` checks this table.

## Rules

- Functions are short and have type annotations and a docstring with `Args`, `Returns` and `Raises`.
- `load_*` reads from outside, `find_*` searches, `list_*` returns several, `check_*` accepts an argument or raises.
- Public functions refuse a wrong argument with a `TypeError` or `ValueError` that names it. Every other failure is an `AmemError`.
- A constant has a comment that says where it comes from: a section of the paper, or our own choice and why.
- The prompts of the paper stay as printed. What we add stands in its own constant.
- `tests/spec` was written from the paper before the code. If one of its tests fails, the code is wrong until the paper shows otherwise.
- Tests need no network, no key and no waiting.

## Common changes

- Another language model: a class with `complete(request)`, see `amem/providers/openai_model.py`.
- Another variant of the method: its name in `Variant` and its steps in `VARIANT_STEPS`, both in `amem/settings/config.py`.
- Another store: a class with `load_revision`, `load_snapshot` and `commit`; call `check_commit` in `commit`, and add it to `tools/prod/stores.py`.
- New tables in the SQLite file: add a step to `_UPGRADES`, `_DOWNGRADES` and `_TABLE_NAMES`, and raise `SCHEMA_VERSION`.
