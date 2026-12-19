"""The leaf modules under the pair verdicts stay importable by ``appraisal``, ``tactical_threat`` and ``hostility`` without a cycle (M1 item 2 step 0).

Static check: the closure of top-level (not function-local, not TYPE_CHECKING) ``src`` imports of each leaf holds none of the three. Then each entry point is
imported first in a fresh interpreter, and the names the old modules still offer are the leaf objects themselves.
"""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
LEAVES = ("src.engine.power_judgement", "src.engine.body_verdicts", "src.engine.observed_acts", "src.engine.region_trauma", "src.engine.perceived_neighbours")
FORBIDDEN = frozenset({"src.engine.appraisal", "src.engine.tactical_threat", "src.engine.hostility"})


def _file(module: str) -> Path | None:
    base = ROOT.joinpath(*module.split("."))
    for candidate in (base.with_suffix(".py"), base / "__init__.py"):
        if candidate.is_file():
            return candidate
    return None


def _top_level_imports(module: str) -> set[str]:
    found: set[str] = set()

    def walk(body):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or (isinstance(node, ast.If) and "TYPE_CHECKING" in ast.dump(node.test)):
                continue
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("src"):
                for alias in node.names:
                    sub = f"{node.module}.{alias.name}"
                    found.add(sub if _file(sub) else node.module)
            elif isinstance(node, ast.Import):
                found.update(a.name for a in node.names if a.name.startswith("src"))
            else:
                for field in ("body", "orelse", "handlers", "finalbody"):
                    walk(getattr(node, field, []))

    walk(ast.parse(_file(module).read_text(encoding="utf-8")).body)
    for name in [*found, module]:  # importing a submodule runs its parent packages
        parts = name.split(".")
        for i in range(2, len(parts)):
            package = ".".join(parts[:i])
            if _file(package) and package != module and not module.startswith(package):
                found.add(package)
    return found


def _closure(module: str) -> set[str]:
    seen, queue = {module}, [module]
    while queue:
        for dep in _top_level_imports(queue.pop()):
            if dep not in seen and _file(dep):
                seen.add(dep)
                queue.append(dep)
    return seen


@pytest.mark.parametrize("leaf", LEAVES)
def test_a_leaf_never_reaches_the_modules_that_will_call_it(leaf):
    assert not _closure(leaf) & FORBIDDEN


ENTRY_POINTS = (
    "src.engine.power_judgement", "src.engine.body_verdicts", "src.engine.observed_acts", "src.engine.appraisal", "src.engine.tactical_threat", "src.engine.hostility",
    "src.engine.cognition", "src.engine.world_dynamics", "src.world.perception.gate",
)


@pytest.mark.parametrize("first", ENTRY_POINTS)
def test_every_entry_point_imports_first_in_a_fresh_interpreter(first):
    order = [first, *[m for m in ENTRY_POINTS if m != first]]
    code = "import importlib\n" + "".join(f"importlib.import_module({m!r})\n" for m in order)
    done = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr


def test_the_old_import_paths_offer_the_leaf_objects_themselves():
    from src.engine import (
        appraisal,
        body_verdicts,
        hostility,
        observed_acts,
        region_trauma,
        tactical_threat,
        world_dynamics,
    )

    for module, leaf, names in (
        (appraisal, body_verdicts, ("perceives", "can_eat", "source_identity", "refuses_body", "species_pair")),
        (hostility, body_verdicts, ("faction_hostile", "is_engaged", "is_wild_creature")),
        (tactical_threat, observed_acts, ("attacked_me_recently", "closed_the_distance", "coming_for", "THREAT_RANGE")),
        (world_dynamics, region_trauma, ("HAZARD_GROWTH_TRAUMA_THRESHOLD",)),
    ):
        for name in names:
            assert getattr(module, name) is getattr(leaf, name), name
