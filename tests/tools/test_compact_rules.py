"""After a compaction the hook prints the owner rules in force (TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.sessions import seat_hook  # noqa: E402
from tools.sessions import seat_notes as sn  # noqa: E402

OLD, NEW = "#1 100", "#1 200"
Row = tuple[str, str, str, str]


def _row(ref: str, text: str = "a rule", status: str = "IN FORCE", date: str = "2026-12-01") -> Row:
    return ref, text, date, status


def _page(*rows: Row) -> str:
    return "\n".join(["# Owner rules", "", "| id | rule | date | status |", "|---|---|---|---|",
                      *(f"| {' | '.join(row)} |" for row in rows)]) + "\n"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", *args],
                   cwd=root, check=True, capture_output=True, text=True, env=dict(os.environ))


def _checkout(root: Path, page: str | None) -> None:
    path = root / sn.RULES_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    if page is None:
        path.unlink(missing_ok=True)
    else:
        path.write_text(page, encoding="utf-8")


def _commit(root: Path, page: str) -> None:
    _checkout(root, page)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "page")


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    """A main checkout whose committed page, with rule OLD in force, is also `origin/main`."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _commit(root, _page(_row(OLD)))
    _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    return root


def _say(cwd: Path, source: str = "compact") -> str:
    out = seat_hook.run({"hook_event_name": "SessionStart", "source": source, "cwd": str(cwd), "session_id": "s"})
    if out is None:
        return ""
    assert isinstance(out, dict)
    assert out["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    return out["hookSpecificOutput"]["additionalContext"]


def _shown(text: str) -> list[str]:
    return [line.split(": ")[0] for line in text.splitlines() if line.startswith("#")]


def test_a_compaction_prints_id_and_text_without_superseded_rows(repo: Path) -> None:
    _checkout(repo, _page(_row("#1 50", "gone", f"SUPERSEDED BY {OLD}"), _row(OLD, "keep it")))
    text = _say(repo)
    assert f"{OLD}: keep it" in text.splitlines()
    assert "gone" not in text and "SUPERSEDED" not in text


@pytest.mark.parametrize("source", ["startup", "resume", "clear", "fork", None])
def test_other_starts_print_nothing(repo: Path, source: str) -> None:
    assert _say(repo, source) == ""


def test_a_row_only_in_the_checkout_is_printed(repo: Path) -> None:
    _checkout(repo, _page(_row(OLD), _row(NEW, "not on main yet")))
    assert _shown(_say(repo)) == [OLD, NEW]


def test_a_row_only_on_main_is_printed(repo: Path) -> None:
    """The checkout is behind: its file is unchanged since an older commit."""
    _commit(repo, _page(_row(OLD, "new words"), _row(NEW)))
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(repo, "reset", "-q", "--hard", "HEAD~1")
    text = _say(repo)
    assert _shown(text) == [OLD, NEW] and f"{OLD}: new words" in text


def test_the_checkouts_uncommitted_words_win(repo: Path) -> None:
    _checkout(repo, _page(_row(OLD, "edited words")))
    text = _say(repo)
    assert _shown(text) == [OLD] and "edited words" in text


@pytest.mark.parametrize("superseded_on_main", [True, False])
def test_a_row_superseded_in_one_copy_is_not_printed(repo: Path, superseded_on_main: bool) -> None:
    newer = _page(_row(OLD, status=f"SUPERSEDED BY {NEW}"), _row(NEW))
    if superseded_on_main:
        _commit(repo, newer)
        _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        _git(repo, "reset", "-q", "--hard", "HEAD~1")
    else:
        _checkout(repo, newer)
    assert _shown(_say(repo)) == [NEW]


def test_one_missing_copy_leaves_the_other(repo: Path) -> None:
    _checkout(repo, None)
    assert _shown(_say(repo)) == [OLD]
    _checkout(repo, _page(_row(NEW)))
    _git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    assert _shown(_say(repo)) == [NEW]


def test_a_worktree_reads_the_main_checkouts_page(repo: Path, tmp_path: Path) -> None:
    _git(repo, "worktree", "add", "-q", "-b", "w", str(tmp_path / "w"))
    _checkout(repo, _page(_row(OLD), _row(NEW)))
    assert _shown(_say(tmp_path / "w")) == [OLD, NEW]


def test_no_page_and_a_broken_read_print_nothing(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    _git(empty, "init", "-q")
    assert _say(empty) == ""
    monkeypatch.setattr(sn, "rules_in_force", lambda _root: 1 / 0)
    assert _say(repo) == ""


def test_over_the_limit_the_list_says_it_is_incomplete_and_names_the_rest(repo: Path) -> None:
    """The size of the u24 page on 2026-12-24: 72 rows, about 17,700 characters."""
    refs = [f"#1093 {7_600_000_000 + n}" for n in range(72)]
    _checkout(repo, _page(*(_row(ref, "x" * 228, date="2026-12-02") for ref in refs)))
    text = _say(repo)
    first, *rows = text.splitlines()
    assert len(text) <= sn.RULES_TEXT_CAP < 10_000
    assert "INCOMPLETE LIST" in first and sn.RULES_REL.as_posix() in first
    shown = _shown("\n".join(rows))
    named = first.split("): ")[-1].split(", ")
    assert shown[-1] == refs[-1] and len(shown) > 20
    assert named + shown == [OLD, *refs]  # every rule is printed or named, once


def test_one_rule_over_the_limit_says_to_read_the_page(repo: Path) -> None:
    _checkout(repo, _page(_row(OLD, "x" * sn.RULES_TEXT_CAP)))
    text = _say(repo)
    assert "too long to print" in text and len(text) < 300


def test_the_hook_process_prints_json(repo: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "sessions" / "seat_hook.py")],
        input=json.dumps({"hook_event_name": "SessionStart", "source": "compact", "cwd": str(repo)}),
        cwd=repo, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert _shown(json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]) == [OLD]
