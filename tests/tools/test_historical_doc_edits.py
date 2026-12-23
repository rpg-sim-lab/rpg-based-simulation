"""Fixture-repo tests for tools/gate_checks/historical_doc_edits.py (TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools.gate_checks import historical_doc_edits as hde

HISTORICAL = "---\nstatus: historical\n---\n# Plan\nLanded: #1, TCK-A; home docs/a.md\nSee `src/x.py`.\n"


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          cwd=root, check=True, capture_output=True, text=True)
    return done.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """One commit holding a historical plan, an active plan and a plan that is not yet marked."""
    (tmp_path / "docs/plans").mkdir(parents=True)
    (tmp_path / "docs/plans/closed.md").write_text(HISTORICAL)
    (tmp_path / "docs/plans/open.md").write_text("---\nstatus: active\n---\n# Open\nSee `src/x.py`.\n")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "seed")
    return tmp_path


def _commit(root: Path, name: str, text: str) -> None:
    (root / name).write_text(text)
    _git(root, "commit", "-qam", "edit")


def _found(root: Path) -> dict:
    return hde.edits_outside_landed(root, "HEAD~1", "HEAD")


def test_an_edit_outside_the_landed_line_is_listed(repo: Path) -> None:
    """Positive control: a path fix in a closed plan is named, with the lines that changed."""
    _commit(repo, "docs/plans/closed.md", HISTORICAL.replace("src/x.py", "src/y.py"))
    found = _found(repo)
    assert list(found) == ["docs/plans/closed.md"]
    assert "-See `src/x.py`." in found["docs/plans/closed.md"]


def test_an_edit_of_the_landed_line_alone_is_silent(repo: Path) -> None:
    """The one allowed edit: the Landed line."""
    _commit(repo, "docs/plans/closed.md", HISTORICAL.replace("Landed: #1,", "Landed: #1, #2,"))
    assert _found(repo) == {}
    assert "no edit outside a Landed line" in hde.render({}, "a", "b")


def test_an_active_plan_edit_and_the_marking_commit_are_silent(repo: Path) -> None:
    """An active doc is edited freely, and the commit that marks a plan historical is not an edit of a historical doc."""
    (repo / "docs/plans/open.md").write_text("---\nstatus: historical\n---\n# Open\nLanded: #3\nSee `src/z.py`.\n")
    _commit(repo, "docs/plans/open.md", (repo / "docs/plans/open.md").read_text())
    assert _found(repo) == {}


def test_main_reports_and_exits_zero_even_with_findings_or_a_bad_ref(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Report only: the exit status is 0 for a finding and for an error."""
    _commit(repo, "docs/plans/closed.md", HISTORICAL.replace("# Plan", "# Plan, reworded"))
    assert hde.main(["--root", str(repo), "--base", "HEAD~1"]) == 0
    assert "1 edited outside the Landed line" in capsys.readouterr().out
    assert hde.main(["--root", str(repo), "--base", "no_such_ref"]) == 0
    assert capsys.readouterr().out.startswith("MARKER:")
