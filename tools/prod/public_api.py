"""Count the public names of the package that lack a docstring or a type annotation."""

import inspect
import json
import sys

import amem


def list_functions(exported: object) -> list[object]:
    """The function itself, or the public functions and properties of a class."""
    if not inspect.isclass(exported):
        return [exported]
    members = [part for name, part in vars(exported).items() if not name.startswith("_") or name == "__init__"]
    functions = [part.fget if isinstance(part, property) else part for part in members]
    return [part for part in functions if inspect.isfunction(part) and part.__module__.startswith("amem")]


def is_untyped(function: object) -> bool:
    """Whether a parameter or the return lacks an annotation."""
    signature = inspect.signature(function)
    parameters = [part for name, part in signature.parameters.items() if name != "self"]
    annotations = [signature.return_annotation, *(part.annotation for part in parameters)]
    return inspect.Signature.empty in annotations


def main() -> None:
    """Print the evidence."""
    exported = {name: getattr(amem, name) for name in amem.__all__}
    functions = {f"{name}.{f.__name__}": f for name, part in exported.items() for f in list_functions(part)}
    generated = {name for name, f in functions.items() if f.__code__.co_filename == "<string>"}
    untyped = [name for name, f in functions.items() if name not in generated and is_untyped(f)]
    constants = [name for name, part in exported.items() if not callable(part)]
    untyped += [name for name in constants if name not in inspect.get_annotations(amem)]
    undocumented = [n for n, part in {**exported, **functions}.items() if n not in generated and not part.__doc__]
    evidence = {"public_symbols": len(exported), "untyped": len(untyped), "undocumented": len(undocumented)}
    print("\n".join([*untyped, *undocumented]))
    print("EVIDENCE " + json.dumps(evidence))
    sys.exit(1 if untyped or undocumented else 0)


if __name__ == "__main__":
    main()
