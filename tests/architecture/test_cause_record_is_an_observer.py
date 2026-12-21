"""The cause record only watches (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES, plan section 11 C4).

The three observer modules write no state and import nothing that applies updates; no behaviour code imports the food observer; the record gets only the prior state."""
from __future__ import annotations

import ast
from pathlib import Path

OBSERVERS = ("src/observability/cause_record.py", "src/observability/tick_facts.py", "src/ai/goals/food_observation.py")
BEHAVIOUR_PACKAGES = ("src/ai", "src/engine", "src/systems")
APPLYING = ("src.engine.apply", "src.engine.executor", "src.core.updates_apply", "src.engine.authoritative")


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names.update(f"{node.module}.{a.name}" for a in node.names)
    return names


def _written_root(target: ast.AST) -> str | None:
    """The name an assignment target writes into (``x.a.b = ...`` and ``x[k] = ...`` write into ``x``); None for a plain name, whose rebinding writes nothing."""
    node, written = target, False
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        node, written = node.value, True
    return node.id if written and isinstance(node, ast.Name) else None


def test_no_observer_function_writes_into_a_parameter_it_was_given_to_read():
    """Only ``self`` and the output rows may be written into; the states, bodies, corpses and the update arrive to be read."""
    for name in OBSERVERS:
        for func in ast.walk(ast.parse(Path(name).read_text(encoding="utf-8"))):
            if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            read_only = {a.arg for a in func.args.args + func.args.kwonlyargs} - {"self", "cls", "rows", "row", "out"}
            for node in ast.walk(func):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, (ast.AugAssign, ast.AnnAssign)) else []
                for target in targets:
                    assert _written_root(target) not in read_only, f"{name}:{node.lineno} writes into {_written_root(target)} in {func.name}"
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "__setattr__":
                    raise AssertionError(f"{name}:{node.lineno} calls __setattr__")


def test_the_observer_modules_import_nothing_that_applies_an_update():
    for name in OBSERVERS:
        imported = _imports(Path(name))
        applying = sorted(i for i in imported if any(i == a or i.startswith(a + ".") for a in APPLYING))
        assert not applying, f"{name} imports {applying}"


def test_no_module_under_ai_engine_or_systems_imports_the_food_observer():
    """C4: a scorer that read it would turn an observation into behaviour."""
    offenders = []
    for package in BEHAVIOUR_PACKAGES:
        for path in sorted(Path(package).rglob("*.py")):
            if path.as_posix() == "src/ai/goals/food_observation.py":
                continue
            if any(i == "src.ai.goals.food_observation" or i.startswith("src.ai.goals.food_observation.") for i in _imports(path)):
                offenders.append(path.as_posix())
    assert offenders == []


def test_the_record_hands_the_food_observer_only_the_prior_state():
    """Every call into the observer from cause_record.py names ``prior`` as its state argument, never ``current`` (a live state's spatial cache is not ours to fill)."""
    tree = ast.parse(Path("src/observability/cause_record.py").read_text(encoding="utf-8"))
    observer_names = {n for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module == "src.ai.goals.food_observation" for n in (a.name for a in node.names)}
    calls = [c for c in ast.walk(tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in observer_names]
    assert calls
    for call in calls:
        passed = {a.id for a in call.args if isinstance(a, ast.Name)}
        assert "current" not in passed, f"line {call.lineno}: {call.func.id} is given the live state"
