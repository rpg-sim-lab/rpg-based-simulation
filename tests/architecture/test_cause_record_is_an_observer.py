"""The cause record only watches (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES, plan section 11 C4).

The three observer modules write no state and import nothing that applies updates; no behaviour code imports the food observer; the record gets only the prior state. Stdlib + ast only: nothing here imports ``src``.

Backstop: the state-hash test through the real kernel (tests/integration/observability/test_the_cause_record_changes_nothing_through_the_real_kernel.py) proves at runtime that state which enters the hash is untouched; these checks catch the write before it runs. Dynamic imports (``importlib``) are out of scope. A forbidden contract in codebase/structure/importlinter.toml is an alternative home for the import rule (follow-up option, not done here)."""
from __future__ import annotations

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OBSERVERS = ("src/observability/cause_record.py", "src/observability/tick_facts.py", "src/ai/goals/food_observation.py",
             # the review record (TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE) and the writer both records share
             "src/observability/review_record.py", "src/observability/review_record_rows.py", "src/observability/row_file.py")
RUN_RECORDS = ("src.observability.cause_record", "src.observability.review_record", "src.observability.review_record_rows", "src.observability.row_file")
BEHAVIOUR_PACKAGES = ("src/actions", "src/ai", "src/cognition", "src/core", "src/domains", "src/economy", "src/engine", "src/entities", "src/progression",
                      "src/quests", "src/strategy", "src/systems", "src/town", "src/world")
FOOD_OBSERVER = "src.ai.goals.food_observation"
APPLYING = ("src.engine.apply", "src.engine.apply_plan", "src.engine.executor", "src.engine.kernel")
# ``rows``/``row``/``out`` are the record's own output. ``footer`` is a fresh dict literal built in CauseRecord.close from counts and counters
# (cause_record.py) and handed to the writer's close(); it holds no entity, state or registry object. Anything else a function is given stays read-only.
READ_ONLY_EXEMPT = {"self", "cls", "rows", "row", "out", "footer"}
MUTATING_CALLS = {"pop", "popitem", "clear", "update", "setdefault", "append", "extend", "insert", "remove", "add", "discard", "sort", "reverse", "__setattr__", "__setitem__", "__delitem__"}


def _module_of(path: Path, root: Path) -> str:
    parts = list(path.relative_to(root).with_suffix("").parts)
    return ".".join(parts)


def _imports(path: Path, root: Path = REPO_ROOT) -> set[str]:
    """Every dotted name a file imports, relative imports resolved against the file's own package."""
    package = _module_of(path, root).split(".")[:-1]  # a module's package, or an __init__'s own package
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package[: len(package) - (node.level - 1)]
                module = ".".join(base + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            if module:
                names.add(module)
                names.update(f"{module}.{a.name}" for a in node.names)
    return names


def _under(name: str, forbidden: tuple[str, ...] | str) -> bool:
    forbidden = (forbidden,) if isinstance(forbidden, str) else forbidden
    return any(name == f or name.startswith(f + ".") for f in forbidden)


def _written_root(target: ast.AST) -> str | None:
    """The name an assignment target writes into (``x.a.b = ...`` and ``x[k] = ...`` write into ``x``); None for a plain name, whose rebinding writes nothing."""
    node, written = target, False
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        node, written = node.value, True
    return node.id if written and isinstance(node, ast.Name) else None


def _root_name(node: ast.AST) -> str | None:
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _writes_into_parameters(source: str) -> list[str]:
    """``line: function writes into name`` for every write into a parameter that arrived to be read."""
    found: list[str] = []
    for func in ast.walk(ast.parse(source)):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        args = func.args
        params = {a.arg for a in args.posonlyargs + args.args + args.kwonlyargs}
        read_only = params - READ_ONLY_EXEMPT
        for node in ast.walk(func):
            targets: list[ast.AST] = []
            if isinstance(node, ast.Assign):
                targets = list(node.targets)
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
                targets = [node.target]
            elif isinstance(node, ast.Delete):
                targets = list(node.targets)
            for target in targets:
                root = _written_root(target)
                if root in read_only:
                    found.append(f"{node.lineno}: {func.name} writes into {root}")
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in {"setattr", "delattr"} and node.args:
                    root = _root_name(node.args[0])
                    if root in read_only:
                        found.append(f"{node.lineno}: {func.name} calls {node.func.id} on {root}")
                elif isinstance(node.func, ast.Attribute) and node.func.attr in MUTATING_CALLS:
                    root = _root_name(node.func.value)
                    if root in read_only:
                        found.append(f"{node.lineno}: {func.name} calls .{node.func.attr}() on {root}")
    return found


def _importers_of_food_observer(root: Path, packages: tuple[str, ...]) -> tuple[list[str], int]:
    offenders, scanned = [], 0
    for package in packages:
        for path in sorted((root / package).rglob("*.py")):
            scanned += 1
            if path.relative_to(root).as_posix() == "src/ai/goals/food_observation.py":
                continue
            if any(_under(i, FOOD_OBSERVER) for i in _imports(path, root)):
                offenders.append(path.relative_to(root).as_posix())
    return offenders, scanned


def _importers_of_run_records(root: Path, packages: tuple[str, ...]) -> tuple[list[str], int]:
    offenders, scanned = [], 0
    for package in packages:
        for path in sorted((root / package).rglob("*.py")):
            scanned += 1
            if any(_under(i, RUN_RECORDS) for i in _imports(path, root)):
                offenders.append(path.relative_to(root).as_posix())
    return offenders, scanned


def _live_state_arguments(source: str) -> list[str]:
    """Calls into the food observer that are handed ``current`` positionally or by keyword."""
    tree = ast.parse(source)
    names = {a.asname or a.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module == FOOD_OBSERVER for a in node.names}
    calls = [c for c in ast.walk(tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in names]
    assert calls, "no call into the food observer found"
    bad = []
    for call in calls:
        values = list(call.args) + [k.value for k in call.keywords]
        if any(isinstance(v, ast.Name) and v.id == "current" for v in values):
            bad.append(f"line {call.lineno}: {call.func.id} is given the live state")
    return bad


def test_no_observer_function_writes_into_a_parameter_it_was_given_to_read():
    """Only ``self`` and the output rows may be written into; the states, bodies, corpses and the update arrive to be read."""
    for name in OBSERVERS:
        path = REPO_ROOT / name
        assert path.is_file(), f"{name} not found under {REPO_ROOT}"
        assert _writes_into_parameters(path.read_text(encoding="utf-8")) == [], name


def test_the_observer_modules_import_nothing_that_applies_an_update():
    for name in OBSERVERS:
        path = REPO_ROOT / name
        assert path.is_file(), f"{name} not found under {REPO_ROOT}"
        applying = sorted(i for i in _imports(path) if _under(i, APPLYING))
        assert not applying, f"{name} imports {applying}"


def test_the_applying_modules_named_here_exist():
    """A check on a name that does not exist is vacuous."""
    for dotted in APPLYING:
        assert (REPO_ROOT / (dotted.replace(".", "/") + ".py")).is_file(), dotted


def test_no_decision_or_simulation_module_imports_the_food_observer():
    """C4: a scorer that read it would turn an observation into behaviour."""
    offenders, scanned = _importers_of_food_observer(REPO_ROOT, BEHAVIOUR_PACKAGES)
    assert scanned > 100, f"only {scanned} files scanned under {REPO_ROOT}"
    for package in BEHAVIOUR_PACKAGES:
        assert any((REPO_ROOT / package).rglob("*.py")), package
    assert offenders == []


def test_no_decision_or_simulation_module_imports_a_run_record():
    """Decision and simulation code never reads the run records or their writer: they are outputs only."""
    offenders, scanned = _importers_of_run_records(REPO_ROOT, BEHAVIOUR_PACKAGES)
    assert scanned > 100, f"only {scanned} files scanned under {REPO_ROOT}"
    assert offenders == []


def test_control_an_import_of_a_run_record_is_caught(tmp_path):
    root = _tree(tmp_path, {"src/engine/x.py": "from src.observability.review_record import ReviewRecord\n",
                            "src/ai/y.py": "from src.observability import review_record_rows\n", "src/systems/z.py": "import os\n"})
    offenders, scanned = _importers_of_run_records(root, BEHAVIOUR_PACKAGES)
    assert sorted(offenders) == ["src/ai/y.py", "src/engine/x.py"] and scanned == 3


def test_the_record_hands_the_food_observer_only_the_prior_state():
    """Every call into the observer from cause_record.py names ``prior`` as its state argument, never ``current`` (a live state's spatial cache is not ours to fill)."""
    source = (REPO_ROOT / "src/observability/cause_record.py").read_text(encoding="utf-8")
    assert _live_state_arguments(source) == []


# negative controls: each check must catch what it claims to catch


def _tree(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return tmp_path


def test_control_a_relative_import_of_the_food_observer_is_caught(tmp_path):
    root = _tree(tmp_path, {
        "src/ai/goals/food_observation.py": "",
        "src/ai/goals/ways.py": "from .food_observation import identity_of\n",
        "src/ai/goals/other.py": "from . import food_observation\n",
        "src/ai/goals/deep.py": "from ..goals.food_observation import x\n",
        "src/engine/ok.py": "import os\n",
    })
    offenders, scanned = _importers_of_food_observer(root, BEHAVIOUR_PACKAGES)
    assert sorted(offenders) == ["src/ai/goals/deep.py", "src/ai/goals/other.py", "src/ai/goals/ways.py"]
    assert scanned == 5


def test_control_an_absolute_import_of_the_food_observer_is_caught(tmp_path):
    root = _tree(tmp_path, {"src/engine/x.py": "from src.ai.goals import food_observation\n", "src/systems/y.py": "from src.ai.goals.food_observation import z\n"})
    offenders, _ = _importers_of_food_observer(root, BEHAVIOUR_PACKAGES)
    assert sorted(offenders) == ["src/engine/x.py", "src/systems/y.py"]


def test_control_a_wrong_root_scans_nothing_and_the_guard_notices(tmp_path):
    offenders, scanned = _importers_of_food_observer(tmp_path, BEHAVIOUR_PACKAGES)
    assert offenders == [] and scanned == 0  # the real test asserts scanned > 100, so this state fails loudly there


def test_control_relative_imports_resolve_against_the_files_own_package(tmp_path):
    root = _tree(tmp_path, {"src/a/b/mod.py": "from .sib import f\nfrom ..up import g\nfrom . import h\n", "src/a/b/__init__.py": "from .sib import f\n"})
    assert {"src.a.b.sib", "src.a.up", "src.a.b.h", "src.a.b"} <= _imports(root / "src/a/b/mod.py", root)
    assert "src.a.b.sib" in _imports(root / "src/a/b/__init__.py", root)


def test_control_writes_through_every_mutation_form_are_caught():
    source = (
        "def f(self, current, prior, rows):\n"
        "    current.entities['x'] = None\n"
        "    current.entities.pop('x', None)\n"
        "    del current.entities['y']\n"
        "    setattr(current, 'tick', 0)\n"
        "    current.count += 1\n"
        "    rows.append(1)\n"
        "    self.cache = {}\n"
    )
    found = _writes_into_parameters(source)
    assert len(found) == 5, found
    assert not any("rows" in f or "self" in f for f in found)


def test_control_a_positional_only_parameter_is_covered():
    assert _writes_into_parameters("def f(state, /):\n    state.x = 1\n")


def test_control_the_live_state_is_caught_positionally_and_by_keyword():
    imp = f"from {FOOD_OBSERVER} import hunger_corpse_target\n"
    assert _live_state_arguments(imp + "hunger_corpse_target(body, current)\n")
    assert _live_state_arguments(imp + "hunger_corpse_target(body, state=current)\n")
    assert _live_state_arguments(imp + "hunger_corpse_target(body, prior)\n") == []


def test_control_the_footer_exemption_does_not_exempt_state_in_the_same_function():
    source = "def close(self, footer, state):\n    footer.update(a=1)\n    state.x.update(b=2)\n"
    found = _writes_into_parameters(source)
    assert len(found) == 1 and "state" in found[0], found


def test_control_sort_and_reverse_on_a_parameter_are_caught():
    assert _writes_into_parameters("def f(self, bodies):\n    bodies.sort()\n")
    assert _writes_into_parameters("def f(self, bodies):\n    bodies.reverse()\n")
    assert _writes_into_parameters("def f(self, rows):\n    rows.sort()\n    rows.reverse()\n") == []  # the record's own output stays writable
