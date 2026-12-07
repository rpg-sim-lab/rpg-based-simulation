"""
tests/architecture/test_goal_choice_trace_guards.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP, test plan T10: the goal-choice trace stays report-only and off the hot path.

1. ``GoalChoiceTraceWriter.write_competition`` reaches no file I/O (hot-path safety contract section 3; same AST rule as
   test_decision_trace_hot_path_no_io.py).
2. The slot module imports nothing from the cognition package or the queue (OFF-mode import isolation).
3. The record builder and the writer use no clock, no random numbers and no uuid; the hook helper in intelligence.py only reads the slot.
4. intelligence.py imports exactly one thing from src.observability: the slot module.
"""
from __future__ import annotations

import ast
import inspect
import subprocess
import sys

from src.observability.cognition import goal_choice_trace, goal_choice_trace_writer
from src.observability.cognition.goal_choice_trace_writer import GoalChoiceTraceWriter
from src.systems.strategic_systems import intelligence

FORBIDDEN_CALL_NAMES = {"open", "write", "flush", "dump", "makedirs"}
FORBIDDEN_MODULES = {"random", "time", "datetime", "uuid", "secrets"}


def _method(cls, name: str) -> ast.FunctionDef:
    tree = ast.parse(inspect.getsource(cls))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise AssertionError(f"{name} not found")


def _call_name(call: ast.Call) -> str:
    func = call.func
    if isinstance(func, ast.Attribute):
        return func.attr
    return func.id if isinstance(func, ast.Name) else ""


def test_write_competition_reaches_no_file_io():
    fn = _method(GoalChoiceTraceWriter, "write_competition")
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            assert _call_name(node) not in FORBIDDEN_CALL_NAMES, f"write_competition() must not call {_call_name(node)}()"
        if isinstance(node, ast.Attribute):
            assert node.attr != "_file", "write_competition() must not touch the file handle"


def test_slot_module_imports_no_cognition_or_queue_modules():
    probe = (
        "import sys\n"
        "import src.observability.active_goal_choice_trace\n"
        "bad = sorted(n for n in sys.modules if n.startswith('src.observability.cognition') or n == 'src.observability.queue')\n"
        "print(','.join(bad))\n"
    )
    out = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=True).stdout.strip()
    assert out == "", f"loaded: {out}"


def _imported_roots(source: str) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            roots.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def test_record_builder_and_writer_use_no_clock_random_or_uuid():
    for module in (goal_choice_trace, goal_choice_trace_writer):
        source = inspect.getsource(module)
        assert not (_imported_roots(source) & FORBIDDEN_MODULES), f"{module.__name__} imports a clock/random/uuid module"
        names = {n.id for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Name)}
        assert "rng" not in names and "random" not in names


def test_hook_helper_only_reads_the_slot_and_calls_the_writer():
    tree = ast.parse(inspect.getsource(intelligence._trace_goal_choice))
    calls = sorted(_call_name(n) for n in ast.walk(tree) if isinstance(n, ast.Call))
    assert calls == ["get_active_goal_choice_writer", "write_competition"]


def test_intelligence_imports_only_the_slot_module_from_the_observability_package():
    tree = ast.parse(inspect.getsource(intelligence))
    imported = sorted(
        node.module for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module and node.module.startswith("src.observability")
    )
    assert imported == ["src.observability.active_goal_choice_trace"]
