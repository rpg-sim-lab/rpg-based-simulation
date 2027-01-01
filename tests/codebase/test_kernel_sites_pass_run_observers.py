"""Every place in ``src/`` and ``tools/`` that builds a kernel, or something that builds one, says who observes the run.

A kernel names no observer itself, so a call that passes none silently stops scoring. The exceptions below are the places that stopped on purpose."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARGUMENT = "run_observers"

# path -> (number of calls without the argument, why)
EXCEPTIONS = {
    "tools/test_architecture/rpg_gate_run.py": (1, "harness_hash covers this file, so an edit makes every gate baseline stale; nothing reads its scores"),
    "tools/rpg_measure/goal_baseline_common.py": (1, "a copy of the gate's kernel; nothing reads its scores"),
    "src/domains/campaigns/orchestrator.py": (1, "its one caller, calibrate_simq.py, scores the event file itself; a domain module does not carry observers"),
    "src/domains/campaigns/runner.py": (1, "only tests call it"),
}


def _needs_observers(call: ast.Call) -> bool:
    func = call.func
    name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
    if name in ("Kernel", "ScenarioRuntimeService"):
        return True
    return name == "restore" and isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "ScenarioCheckpointer"


def calls_without_observers(source: str) -> list[int]:
    """The line numbers of the construction calls in ``source`` that pass no ``run_observers``."""
    return [node.lineno for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Call) and _needs_observers(node) and ARGUMENT not in {keyword.arg for keyword in node.keywords}]


def _found() -> dict[str, list[int]]:
    found = {}
    for directory in ("src", "tools"):
        for path in sorted((ROOT / directory).rglob("*.py")):
            lines = calls_without_observers(path.read_text(encoding="utf-8"))
            if lines:
                found[path.relative_to(ROOT).as_posix()] = lines
    return found


def test_every_construction_site_passes_observers_or_is_listed_with_a_reason():
    found = _found()
    unlisted = {path: lines for path, lines in found.items() if len(lines) != EXCEPTIONS.get(path, (0, ""))[0]}
    assert not unlisted, f"pass {ARGUMENT}= (src/observability/standard_run_observers.py) or list the site with a reason: {unlisted}"


def test_no_exception_outlives_its_call():
    found = _found()
    stale = [path for path, (count, _) in EXCEPTIONS.items() if len(found.get(path, [])) != count]
    assert not stale, f"these exceptions no longer match the code: {stale}"


def test_a_planted_call_without_the_argument_is_reported():
    planted = "Kernel(profile, state, rng)\nScenarioRuntimeService(spec)\nScenarioCheckpointer.restore(path, spec)\nKernel(p, s, r, run_observers=())\n"
    assert calls_without_observers(planted) == [1, 2, 3]
