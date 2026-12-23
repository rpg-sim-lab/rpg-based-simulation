"""The 5 generated mechanism views build from registries/mechanisms.yaml; none of them is committed.

TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED: in place of "committed file equals generator output", each generator runs on
the real registry and its output passes the view's structural checks, and a broken registry fails the generator.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


REPO_ROOT = Path(__file__).resolve().parents[3]
_REGISTRY = REPO_ROOT / "registries" / "mechanisms.yaml"

def _named(text: str, names: set[str]) -> set[str]:
    return {n for n in names if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", text)}


def _all_ids(mechanisms: list[dict]) -> set[str]:
    return {m["id"] for m in mechanisms}


def _all_systems(mechanisms: list[dict]) -> set[str]:
    return {name for m in mechanisms for name in m.get("systems") or []}


# generator script -> (output name, text every build must carry, names from the registry it must list)
_VIEWS = {
    "generate_mechanism_verification_view.py": ("mechanism_verification_view.md", "Do not hand-edit", _all_ids),
    "generate_mechanism_priority_view.py": ("mechanism_priority_view.md", "| Mechanism | Layer | State |", None),
    "generate_mechanism_registry_view.py": ("mechanism_registry_view.md", "Mechanism Registry View", _all_ids),
    "generate_mechanism_system_rollup_view.py": ("mechanism_system_rollup_view.md", "Do not hand-edit", _all_systems),
    "generate_mechanism_registry_html.py": ("mechanism_registry.html", "<title>Mechanism Registry</title>", _all_ids),
}


def _generate(script: str, registry: Path, out: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, f"tools/mechanism_registry/{script}", "--registry", str(registry), "--output", str(out)],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=60,
    )


@pytest.mark.parametrize("script", sorted(_VIEWS))
def test_view_of_the_real_registry_has_its_structure(script: str, tmp_path: Path) -> None:
    name, marker, listed = _VIEWS[script]
    out = tmp_path / name
    run = _generate(script, _REGISTRY, out)
    assert run.returncode == 0, run.stdout + run.stderr
    text = out.read_text(encoding="utf-8")
    assert marker in text
    mechanisms = yaml.safe_load(_REGISTRY.read_text(encoding="utf-8"))["mechanisms"]
    if listed is None:  # the priority view is a top-N list: it must name at least one real mechanism
        assert _named(text, _all_ids(mechanisms))
    else:
        expected = listed(mechanisms)
        assert expected and expected - _named(text, expected) == set()


@pytest.mark.parametrize("script", sorted(_VIEWS))
def test_unparseable_registry_fails_the_generator(script: str, tmp_path: Path) -> None:
    """Positive control: no generator writes a view from a registry it cannot read."""
    broken = tmp_path / "mechanisms.yaml"
    broken.write_text("mechanisms: [ {id: a\n", encoding="utf-8")
    out = tmp_path / _VIEWS[script][0]
    assert _generate(script, broken, out).returncode != 0
    assert not out.exists()


def _validate_cli(path: Path) -> subprocess.CompletedProcess:
    # The CLI, not registry.validate() in-process: this directory's conftest patches the system-registry loader to {}.
    return subprocess.run(
        [sys.executable, "tools/mechanism_registry/registry.py", str(path)],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=60,
    )


def test_real_registry_validates() -> None:
    result = _validate_cli(_REGISTRY)
    assert result.returncode == 0, result.stdout + result.stderr


def test_broken_registry_fails_validation(tmp_path: Path) -> None:
    """Positive control: a depends_on edge to a mechanism that does not exist makes the validator fail."""
    data = yaml.safe_load(_REGISTRY.read_text(encoding="utf-8"))
    data["mechanisms"][0]["depends_on"] = list(data["mechanisms"][0].get("depends_on") or []) + ["no_such_mechanism_xyz"]
    broken = tmp_path / "mechanisms.yaml"
    broken.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    result = _validate_cli(broken)
    assert result.returncode == 1 and "no_such_mechanism_xyz" in result.stdout
