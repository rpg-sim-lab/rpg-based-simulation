"""Fixture-tree tests for tools/search/doc_classification_list.py (TCK-20261116-DOC-CLASSIFICATION-LIST)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools.search import doc_classification_list as dcl


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def _repo(tmp_path: Path) -> Path:
    files = {
        "tools/real.py": "",
        "docs/a.md": "---\nstatus: active\n---\n# Damage formula calculation rules\n"
        "`tools/real.py:12` `tools/real.py --flag` `tools/` `tools/gone.py` `tools/*.py` tools/unquoted.py\n",
        "docs/b.md": "# The damage formula calculation rules\n",
        "docs/brainstorm/idea.md": "# An idea\n",
        "docs/plans/closed.md": "---\nstatus: historical\n---\n# Closed plan\n`tools/gone.py` `tools/also_gone.py`\n",
        "docs/brainstorm/dated.md": "---\nstatus: historical\n---\n# Old\n",
        "docs/archive/old.md": "# Damage formula calculation rules\n",
    }
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "seed")
    return tmp_path


def test_rows_report_status_dead_paths_and_restatement(tmp_path: Path) -> None:
    """Status, dead paths, restatement and the archive exclusion."""
    rows = {r.path: r for r in dcl.build_rows(_repo(tmp_path), "HEAD")}

    assert "docs/archive/old.md" not in rows
    assert rows["docs/a.md"].status == "active"
    assert rows["docs/b.md"].status is None
    assert rows["docs/a.md"].dead_paths == 1
    assert rows["docs/a.md"].restated_by == ["docs/b.md"]
    assert rows["docs/brainstorm/idea.md"].restated_by == []
    assert rows["docs/a.md"].last_changed != "unknown"


def test_report_names_statusless_brainstorm_and_writes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The report lists status-less brainstorm documents and leaves the tree clean."""
    root = _repo(tmp_path)

    assert dcl.main(["--root", str(root)]) == 0

    out = capsys.readouterr().out
    section = out.split("documents with no status (1)")[1].split("## All documents")[0]
    assert "docs/brainstorm/idea.md" in section
    status = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=True)
    assert status.stdout == ""


def test_working_tree_edits_are_not_read(tmp_path: Path) -> None:
    """Reads come from the commit, not the working tree."""
    root = _repo(tmp_path)
    (root / "docs" / "b.md").write_text("---\nstatus: active\n---\n# changed\n", encoding="utf-8")

    rows = {r.path: r for r in dcl.build_rows(root, "HEAD")}

    assert rows["docs/b.md"].status is None


def test_a_historical_document_shows_no_dead_paths(tmp_path: Path) -> None:
    """R16: a frozen plan is skipped, and the same dead paths in an active document are still counted."""
    rows = {r.path: r for r in dcl.build_rows(_repo(tmp_path), "HEAD")}

    assert rows["docs/plans/closed.md"].status == "historical"
    assert rows["docs/plans/closed.md"].dead_paths == 0
    assert rows["docs/a.md"].dead_paths == 1
