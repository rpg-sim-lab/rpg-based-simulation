"""``MemoryModel.dangers`` has one reader and writer module, ``src/engine/danger_reports.py`` (TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT).

The record, its canonical dict and its checkpoint row are the only other places the attribute may be named."""
import ast
from pathlib import Path

import pytest

pytestmark = pytest.mark.architecture

REPO = Path(__file__).resolve().parents[2]
READER = "src/engine/danger_reports.py"
ALLOWED = frozenset({READER, "src/core/cognition.py"})
ATTRIBUTE = "dangers"


def _sites(source: str) -> int:
    return sum(isinstance(node, ast.Attribute) and node.attr == ATTRIBUTE for node in ast.walk(ast.parse(source)))


def test_only_the_reader_module_names_the_attribute():
    files = sorted((REPO / "src").rglob("*.py"))
    assert len(files) > 500
    named = {p.relative_to(REPO).as_posix() for p in files if _sites(p.read_text(encoding="utf-8"))}
    assert READER in named
    assert named <= ALLOWED


def test_the_scan_sees_a_read():
    assert _sites("x = entity.cognition.memory.dangers") == 1
    assert _sites("x = {'dangers': 1}") == 0
