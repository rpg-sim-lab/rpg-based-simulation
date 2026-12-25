"""Fixture-repo tests for tools/gate_checks/doc_line_references.py (TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools.gate_checks import doc_line_references as dlr

ACTIVE = "---\nstatus: active\n---\n# Doc\n"


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          cwd=root, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def _write(root: Path, name: str, text: str) -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text)


def _commit(root: Path, name: str, text: str) -> None:
    _write(root, name, text)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "edit")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """One commit holding one doc of each group, each with one line reference."""
    _write(tmp_path, "docs/guides/live.md", ACTIVE + "See `src/a.py:10`.\n")
    _write(tmp_path, "docs/mechanics/x.md", ACTIVE + "See `src/b.py:20`.\n\nSecond paragraph.\n")
    _write(tmp_path, "docs/guides/run_2026-12-01.md", ACTIVE + "See `src/c.py:30`.\n")
    _write(tmp_path, "docs/guides/old.md", "---\nstatus: historical\n---\nSee `src/d.py:40`.\n")
    _write(tmp_path, "docs/guidelines/intentional_divergences.md", ACTIVE + "See `src/e.py:50`.\n")
    _write(tmp_path, "docs/plans/outside.md", ACTIVE + "See `src/f.py:60`.\n")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "seed")
    return tmp_path


@pytest.mark.parametrize("written", [
    "x.py:12", "x.py:12-40", "x.py:37,52", "src/a/b.md:3", "f.yaml:1", "f.yml:1", "f.json:1", "f.jsonl:1", "f.js:1",
    "f.ts:1", "f.tsx:1", "f.sh:1", "f.toml:1", "#L12", "#L12-L40", "L12-L40", "L12-40", "line 12", "Lines 12-40",
    "lines 12 to 40", "line ~12",
])
def test_each_form_is_found_once(written: str) -> None:
    """Positive control, one per form."""
    assert dlr.references(f"See (`{written}`) there.\n") == [(1, written)]


@pytest.mark.parametrize("text", [
    "`resolve_attack` decides it.", "See `src/engine/combat.py`.", "Layer L4 holds it.", "About 100 lines long.",
    "At 12:30 it starts.", "Open localhost:8000 first.", "```\nx.py:12 and line 12\n```",
    "~~~~\n```\nx.py:12\n~~~~",
])
def test_what_is_not_a_reference(text: str) -> None:
    """Negative controls: a symbol, a bare path, a layer name, a length, a time, a port, a fenced block."""
    assert dlr.references(text) == []


def test_reading_resumes_after_a_fence(repo: Path) -> None:
    """The line number counts the fenced lines too."""
    assert dlr.references("```\nline 1\n```\nx.py:2\n") == [(4, "x.py:2")]


def test_each_doc_lands_in_its_group(repo: Path) -> None:
    """Living, RPG, and the three kinds of record; a doc outside the folders is not scanned."""
    found = dlr.scan(repo)
    assert list(found["living"]) == ["docs/guides/live.md"]
    assert list(found["rpg"]) == ["docs/mechanics/x.md"]
    assert sorted(found["record"]) == [
        "docs/guidelines/intentional_divergences.md", "docs/guides/old.md", "docs/guides/run_2026-12-01.md",
    ]
    report = dlr.render(found)
    assert "docs/guides/live.md:5  src/a.py:10" in report
    assert "docs/mechanics/x.md: 1" in report and "src/b.py:20" not in report


def test_a_reference_added_to_an_rpg_doc_is_listed_and_the_old_one_is_not(repo: Path) -> None:
    """The forward-only report fires on the added reference alone."""
    _commit(repo, "docs/mechanics/x.md", ACTIVE + "See `src/b.py:20`.\n\nAlso `src/b.py:99`.\n")
    assert dlr.added(repo, "HEAD~1", "HEAD") == {"docs/mechanics/x.md": [(7, "src/b.py:99")]}


def test_moved_and_untouched_text_is_silent(repo: Path) -> None:
    """A moved paragraph, and a moved file, add nothing."""
    _commit(repo, "docs/mechanics/x.md", ACTIVE + "Second paragraph.\n\nSee `src/b.py:20`.\n")
    assert dlr.added(repo, "HEAD~1", "HEAD") == {}
    _git(repo, "mv", "docs/mechanics/x.md", "docs/mechanics/y.md")
    _git(repo, "commit", "-qm", "rename")
    assert dlr.added(repo, "HEAD~1", "HEAD") == {}


def test_a_reference_added_to_a_record_is_silent_and_a_new_doc_is_listed(repo: Path) -> None:
    """Records keep their numbers; a new living doc is all surplus."""
    _commit(repo, "docs/guides/old.md", "---\nstatus: historical\n---\nSee `src/d.py:40` and `src/d.py:41`.\n")
    assert dlr.added(repo, "HEAD~1", "HEAD") == {}
    _commit(repo, "docs/guides/new.md", ACTIVE + "See line 7.\n")
    assert dlr.added(repo, "HEAD~1", "HEAD") == {"docs/guides/new.md": [(5, "line 7")]}


def test_what_the_base_branch_removed_is_not_counted_as_added(repo: Path) -> None:
    """The comparison starts at the merge base, not at the tip of the base ref."""
    _git(repo, "branch", "work")
    _commit(repo, "docs/guides/live.md", ACTIVE + "See `src/a.py`.\n")
    tip = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-q", "work")
    _commit(repo, "docs/guides/live.md", ACTIVE + "See `src/a.py:10`, reworded.\n")
    assert dlr.added(repo, tip, "HEAD") == {}


def test_main_exits_zero_with_findings_and_with_a_bad_ref(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Report only: the exit status is 0 for a finding and for an error."""
    assert dlr.main(["--root", str(repo)]) == 0
    assert "living: 1 line references in 1 docs" in capsys.readouterr().out
    assert dlr.main(["--root", str(repo), "--base", "no_such_ref"]) == 0
    assert capsys.readouterr().out.startswith("MARKER:")
