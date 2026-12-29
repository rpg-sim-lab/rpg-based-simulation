"""After a compaction the hook prints the owner rules in force (TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE)."""
from __future__ import annotations

import json
import os
import shutil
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


@pytest.fixture(autouse=True)
def _a_seat_without_the_game_page(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sn, "_pages_of_session", lambda _payload: (sn.RULES_REL,))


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


def _say(cwd: Path, source: str | None = "compact", part: int = 1) -> str:
    out = seat_hook.run({"hook_event_name": "SessionStart", "source": source, "cwd": str(cwd), "session_id": "s"}, part)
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
def test_other_starts_print_nothing(repo: Path, source: str | None) -> None:
    assert _say(repo, source) == _say(repo, source, part=2) == ""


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


def test_the_newer_words_are_chosen_per_row(repo: Path) -> None:
    """The checkout edited one row and is behind `origin/main` on another."""
    _commit(repo, _page(_row(OLD), _row(NEW, "old words")))
    _commit(repo, _page(_row(OLD), _row(NEW, "words on main")))
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(repo, "reset", "-q", "--hard", "HEAD~1")
    _checkout(repo, _page(_row(OLD, "edited words"), _row(NEW, "old words")))
    assert _say(repo).splitlines()[1:] == [f"{OLD}: edited words", f"{NEW}: words on main"]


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


def test_words_committed_in_the_checkout_but_not_on_main_win(repo: Path) -> None:
    _commit(repo, _page(_row(OLD, "words not pushed yet")))
    assert f"{OLD}: words not pushed yet" in _say(repo).splitlines()


def test_a_row_changed_in_both_copies_shows_both_wordings(repo: Path) -> None:
    _commit(repo, _page(_row(OLD, "words on main")))
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(repo, "reset", "-q", "--hard", "HEAD~1")
    _checkout(repo, _page(_row(OLD, "edited words")))
    text = _say(repo)
    assert _shown(text) == [OLD] and "edited words" in text and "words on main" in text


def test_one_missing_copy_leaves_the_other_and_one_line_says_so(repo: Path) -> None:
    assert "could not be read" not in _say(repo)
    _checkout(repo, None)
    text = _say(repo)
    assert _shown(text) == [OLD] and text.count("could not be read from the main checkout;") == 1
    _checkout(repo, _page(_row(NEW)))
    _git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    text = _say(repo)
    assert _shown(text) == [NEW] and text.count("could not be read from `origin/main`;") == 1


def test_a_git_show_that_hangs_leaves_the_checkouts_copy_within_the_hooks_time_limit(repo: Path, tmp_path: Path) -> None:
    """The settings entry stops the hook after 5 seconds; then nothing at all would be printed."""
    real = shutil.which("git")
    fake = tmp_path / "bin" / "git"
    fake.parent.mkdir()
    fake.write_text(f'#!/bin/sh\ncase "$1" in show|merge-base) exec sleep 30;; esac\nexec {real} "$@"\n', encoding="utf-8")
    fake.chmod(0o755)
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "sessions" / "seat_hook.py")],
        input=json.dumps({"hook_event_name": "SessionStart", "source": "compact", "cwd": str(repo)}),
        cwd=repo, capture_output=True, text=True, timeout=5,
        env={**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"})
    text = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert _shown(text) == [OLD] and "could not be read from `origin/main`;" in text


def test_a_row_the_format_check_rejects_is_reported(repo: Path) -> None:
    _checkout(repo, _page(_row(OLD), _row(NEW, "one | too many cells")))
    text = _say(repo)
    assert _shown(text) == [OLD] and "in the main checkout has 1 format error(s)" in text


def test_a_worktree_reads_the_main_checkouts_page(repo: Path, tmp_path: Path) -> None:
    _git(repo, "worktree", "add", "-q", "-b", "w", str(tmp_path / "w"))
    _checkout(repo, _page(_row(OLD), _row(NEW)))
    assert _shown(_say(tmp_path / "w")) == [OLD, NEW]


def test_no_page_is_one_line_and_a_broken_read_prints_nothing(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    _git(empty, "init", "-q")
    text = _say(empty)
    assert "could not be read" in text and len(text.splitlines()) == 1
    assert _say(empty, part=2) == ""
    monkeypatch.setattr(sn, "rules_in_force", lambda _root, _pages: 1 / 0)
    assert _say(repo) == ""


def test_part_two_is_silent_when_part_one_holds_every_rule(repo: Path) -> None:
    text = _say(repo)
    assert "separate hook output" not in text and "(1 of 1," in text
    assert _say(repo, part=2) == ""


@pytest.mark.parametrize(("count", "complete"), [(60, True), (100, False)])
def test_every_rule_is_printed_or_named_once_across_both_parts(repo: Path, count: int, complete: bool) -> None:
    """60 rows are about 14,900 characters and fit in two outputs; 100 rows do not."""
    refs = [f"#1093 {7_600_000_000 + n}" for n in range(count)]
    _checkout(repo, _page(*(_row(ref, "x" * 228, date="2026-12-02") for ref in refs)))
    newer, older = _say(repo), _say(repo, part=2)
    assert max(len(newer), len(older)) <= sn.RULES_TEXT_CAP < 10_000
    assert "are in a separate hook output" in newer.splitlines()[0]
    head = older.splitlines()[0]
    assert ("INCOMPLETE LIST" in head and sn.RULES_REL.as_posix() in head) is not complete
    named = [] if complete else head.split("): ")[-1].split(", ")
    assert named + _shown(older) + _shown(newer) == [OLD, *refs]


def test_a_rule_longer_than_an_output_is_named(repo: Path) -> None:
    _checkout(repo, _page(_row(OLD, "x" * sn.RULES_TEXT_CAP), _row(NEW)))
    assert _shown(_say(repo)) == [NEW]
    older = _say(repo, part=2)
    assert older.endswith(OLD) and "INCOMPLETE LIST" in older and len(older) < 400


@pytest.mark.parametrize("part", [1, 2])
@pytest.mark.parametrize("game", [False, True])
def test_the_real_pages_stay_under_claude_codes_limit(monkeypatch: pytest.MonkeyPatch, part: int, game: bool) -> None:
    if game:
        monkeypatch.setattr(sn, "_pages_of_session", lambda _payload: (sn.RULES_REL, sn.GAME_RULES_REL))
    assert len(_say(REPO_ROOT, part=part)) < 10_000


GAME = "#1 300"


def _game_checkout(root: Path, common: str, game: str) -> None:
    _checkout(root, common)
    (root / sn.GAME_RULES_REL).write_text(game, encoding="utf-8")


@pytest.mark.parametrize(("pages", "shown"), [((sn.RULES_REL,), [OLD]), ((sn.RULES_REL, sn.GAME_RULES_REL), [OLD, GAME])])
def test_only_a_game_seat_gets_the_game_rules(repo: Path, monkeypatch: pytest.MonkeyPatch, pages: tuple[Path, ...],
                                              shown: list[str]) -> None:
    monkeypatch.setattr(sn, "_pages_of_session", lambda _payload: pages)
    _game_checkout(repo, _page(_row(OLD)), _page(_row(GAME)))
    assert _shown(_say(repo)) == shown


def test_a_rule_moved_to_the_game_page_is_gone_from_the_common_text_while_main_still_has_it_there(repo: Path) -> None:
    """`origin/main` has both rows on the common page; the checkout moved one to the game page."""
    _commit(repo, _page(_row(OLD), _row(GAME)))
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    _game_checkout(repo, _page(_row(OLD)), _page(_row(GAME)))
    assert _shown(_say(repo)) == [OLD]


def test_a_rule_in_the_replaced_list_is_not_printed_while_main_still_has_it_in_force(repo: Path) -> None:
    _checkout(repo, _page(_row(NEW)) + f"\n## Replaced rules\n\n- {OLD} -> {NEW}\n")
    assert _shown(_say(repo)) == [NEW]


def test_a_game_seat_is_told_when_the_game_page_is_missing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sn, "_pages_of_session", lambda _payload: (sn.RULES_REL, sn.GAME_RULES_REL))
    text = _say(repo)
    assert _shown(text) == [OLD] and f"{sn.GAME_RULES_REL.as_posix()} or from" in text


@pytest.mark.parametrize(("args", "shown"), [([], [NEW]), (["--rules-part", "2"], [OLD])])
def test_the_hook_process_prints_its_part_as_json(repo: Path, args: list[str], shown: list[str]) -> None:
    _checkout(repo, _page(_row(OLD, "x" * 5000), _row(NEW, "x" * 5000)))
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "sessions" / "seat_hook.py"), *args],
        input=json.dumps({"hook_event_name": "SessionStart", "source": "compact", "cwd": str(repo)}),
        cwd=repo, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert _shown(json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]) == shown
