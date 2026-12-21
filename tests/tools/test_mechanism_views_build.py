"""The 5 generated mechanism views build from registries/mechanisms.yaml without touching the working tree.

TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED (stage A): the CI parallel run builds each view with `--output`; this test
proves that call works on the real registry, that each output has its structure, and that a broken registry fails
the validator the views depend on (positive control). Stage B drops the committed copies.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tools.mechanism_registry import registry

REPO_ROOT = Path(__file__).resolve().parents[2]
_REGISTRY = REPO_ROOT / "registries" / "mechanisms.yaml"
_VIEWS_DIR = REPO_ROOT / "docs" / "brainstorm"

# generator script -> (committed copy name, text every build must carry)
_VIEWS = {
    "generate_mechanism_verification_view.py": ("mechanism_verification_view.md", "Do not hand-edit"),
    "generate_mechanism_priority_view.py": ("mechanism_priority_view.md", "Mechanism Priority View"),
    "generate_mechanism_registry_view.py": ("mechanism_registry_view.md", "Mechanism Registry View"),
    "generate_mechanism_system_rollup_view.py": ("mechanism_system_rollup_view.md", "Do not hand-edit"),
    "generate_mechanism_registry_html.py": ("mechanism_registry.html", "<title>Mechanism Registry</title>"),
}


@pytest.mark.parametrize("script", sorted(_VIEWS))
def test_view_builds_into_tmp_path_and_leaves_the_committed_copy_alone(script: str, tmp_path: Path) -> None:
    name, marker = _VIEWS[script]
    committed = _VIEWS_DIR / name
    before = committed.read_bytes() if committed.exists() else None
    out = tmp_path / name
    run = subprocess.run(
        [sys.executable, f"tools/mechanism_registry/{script}", "--output", str(out)],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    text = out.read_text(encoding="utf-8")
    assert marker in text and len(text) > 500
    assert (committed.read_bytes() if committed.exists() else None) == before


def test_real_registry_validates() -> None:
    data = yaml.safe_load(_REGISTRY.read_text(encoding="utf-8"))
    assert registry.validate(data) == []


def test_broken_registry_fails_validation() -> None:
    """Positive control: a depends_on edge to a mechanism that does not exist is reported."""
    data = yaml.safe_load(_REGISTRY.read_text(encoding="utf-8"))
    data["mechanisms"][0]["depends_on"] = list(data["mechanisms"][0].get("depends_on") or []) + ["no_such_mechanism_xyz"]
    errors = registry.validate(data)
    assert any("no_such_mechanism_xyz" in e for e in errors)
