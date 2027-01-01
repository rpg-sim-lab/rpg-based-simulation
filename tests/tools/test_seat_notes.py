"""TCK-20261213-SEAT-NOTES-FOLLOW-ONE-RULES-PAGE-AND-ONE-TEMPLATE: the rules page format, stale notes, start lines."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from tools.sessions import seat_notes as sn  # noqa: E402

OLD, NEW = "7000000001", "7000000002"
PAGE = f"""# Rules in force

| id | rule | date | status |
|---|---|---|---|
| #715 {OLD} | ask before every run | 2026-01-01 | SUPERSEDED BY #1093 {NEW} |
| #1093 {NEW} | planners approve runs | 2026-02-01 | IN FORCE |
"""
# the interim rpg-designer note before the template: a Reconciled line with a decision id and a main sha only
INTERIM = f"# Handover\nReconciled against: #1093 owner decisions up to {NEW}, origin/main f18814fbc.\n"


def test_a_good_page_parses_without_errors() -> None:
    """A valid page yields its rows and no error."""
    rules, errors = sn.parse_rules(PAGE)
    assert errors == [] and [rule.superseded for rule in rules] == [True, False]


@pytest.mark.parametrize(("old", "new", "error"), [
    (f"#1093 {NEW} | planners", "1093 | planners", "is not `#<issue> <comment id>`"),
    ("2026-02-01", "Feb 1", "is not YYYY-MM-DD"),
    (f"#1093 {NEW} | planners", f"other#1 {NEW} | planners", "is not `#<issue> <comment id>`"),
    ("| IN FORCE |", "| maybe |", "is not `IN FORCE`"),
    ("| planners approve runs ", "| ", "empty rule"),
    (f"SUPERSEDED BY #1093 {NEW}", "SUPERSEDED BY #1093 7999999999", "which is not a row"),
    (f"#1093 {NEW} | planners", f"#715 {OLD} | planners", "appears twice"),
    ("| id | rule | date | status |", "| id | rule |", "no `| id | rule | date | status |` table"),
])
def test_a_bad_row_is_reported(old: str, new: str, error: str) -> None:
    """Each way a row can be wrong is named."""
    assert PAGE.count(old) >= 1
    errors = sn.parse_rules(PAGE.replace(old, new, 1))[1]
    assert any(error in line for line in errors), errors


PRIVATE = PAGE.replace(f"#1093 {NEW}", f"rpg-private#2 {NEW}")


def test_a_row_may_cite_the_private_owner_log(repo: dict[str, Any]) -> None:
    """The private log's ids work as a row id, a replacement and a flagged citation."""
    rules, errors = sn.parse_rules(f"{PRIVATE}\n## Replaced rules\n\n- rpg-private#2 7000000011, #1093 7000000012 -> rpg-private#2 {NEW}\n")
    assert errors == [] and [rule.superseded for rule in rules] == [True, False, True, True]
    page = sn.Page(tuple(rules), None, None)
    assert sn.note_flags(_note("2026-12-31", f"- ask first ({OLD})\n"), page, repo["root"]) == [
        f"cites #715 {OLD}, SUPERSEDED BY rpg-private#2 {NEW}"]


def test_fetch_looks_for_a_comment_in_the_repository_its_id_names(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []

    def run(command: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        asked.append(command[2])
        issue = 2 if "rpg-private" in command[2] else 715
        return subprocess.CompletedProcess(command, 0, f"https://api.github.com/x/issues/{issue}\n", "")

    monkeypatch.setattr(sn.subprocess, "run", run)
    assert sn._missing_comments(sn.parse_rules(PRIVATE)[0]) == []
    assert asked == [f"repos/{{owner}}/{{repo}}/issues/comments/{OLD}", f"repos/{{owner}}/rpg-private/issues/comments/{NEW}"]


def test_the_tracked_page_passes_the_format_check() -> None:
    """The committed rules page is valid."""
    for page in (sn.RULES_REL, sn.GAME_RULES_REL):
        assert sn.parse_rules((REPO_ROOT / page).read_text(encoding="utf-8"))[1] == []


REPLACED = f"\n## Replaced rules\n\nOld ids.\n\n- #715 11, #1093 12 -> #1093 {NEW}\n"


def test_a_replaced_list_is_read_as_superseded_ids() -> None:
    rules, errors = sn.parse_rules(PAGE + REPLACED)
    assert errors == []
    assert [(r.ref, r.status) for r in rules[-2:]] == [("#715 11", f"SUPERSEDED BY #1093 {NEW}"), ("#1093 12", f"SUPERSEDED BY #1093 {NEW}")]


@pytest.mark.parametrize(("line", "error"), [
    ("- 11 -> 12", "not `- #<issue> <id>"),
    (f"- #1093 {NEW} -> #1093 {NEW}", "appears twice"),
    ("- #715 11 -> #1093 99", "is not a row"),
])
def test_a_bad_replaced_line_is_an_error(line: str, error: str) -> None:
    assert any(error in e for e in sn.parse_rules(f"{PAGE}\n## Replaced rules\n\n{line}\n")[1])


@pytest.mark.parametrize(("seat", "game"), [
    ("rpg-planner", True), ("rpg-implementer-2", True), ("testing-planner", True), ("lead-planner-u24", True),
    ("agent-working-planner-u24", False), ("codebase-planner", False), (None, True), ("no-such-seat", True),
])
def test_which_seats_read_the_game_page(seat: str | None, game: bool) -> None:
    assert sn.rule_pages(seat) == ((sn.RULES_REL, sn.GAME_RULES_REL) if game else (sn.RULES_REL,))


def test_a_game_seat_is_told_to_reread_both_pages(repo: dict[str, Any]) -> None:
    root, rel = repo["root"], ".claude/handover/seat.md"
    (root / ".claude" / "handover").mkdir(parents=True)
    (root / rel).write_text("# Handover\n")
    text = sn.start_lines(rel, root, (sn.RULES_REL, sn.GAME_RULES_REL))
    assert sn.RULES_REL.as_posix() in text and sn.GAME_RULES_REL.as_posix() in text


def test_a_change_of_the_game_page_makes_only_a_game_seats_note_old(repo: dict[str, Any]) -> None:
    root = repo["root"]
    (root / sn.GAME_RULES_REL).write_text(PAGE)
    subprocess.run(["git", "add", sn.GAME_RULES_REL.as_posix()], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "game page"], cwd=root, check=True)
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=root, check=True)
    both = sn.load_page(root, (sn.RULES_REL, sn.GAME_RULES_REL))
    assert sn.note_flags(_note(repo["head"]), sn.load_page(root), root) == []
    assert any("older than" in flag for flag in sn.note_flags(_note(repo["head"]), both, root))


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture()
def repo(tmp_path: Path) -> dict[str, Any]:
    """A repository whose origin/main changed the rules page once after `before`."""
    root = tmp_path / "repo"
    (root / sn.RULES_REL).parent.mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(root))
    _git(root, "commit", "-q", "--allow-empty", "-m", "before")
    before = _git(root, "rev-parse", "HEAD")
    (root / sn.RULES_REL).write_text(PAGE)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "rules")
    _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    head = _git(root, "rev-parse", "HEAD")
    (root / sn.RULES_REL).write_text("a stale worktree copy without a table")
    return {"root": root, "before": before, "head": head}


def _note(version: str, extra: str = "") -> str:
    return f"# Handover\nReconciled against: main abc1234, rules_in_force {version}, newest #1093 {NEW}\n{extra}"


def test_flags(repo: dict[str, Any]) -> None:
    """Missing line, old version and superseded citation each flag a note."""
    root, page = repo["root"], sn.load_page(repo["root"])
    assert page.change_sha == repo["head"] and len(page.rules) == 2
    assert sn.note_flags(_note(repo["head"][:9]), page, root) == []
    assert sn.note_flags(_note(page.change_date), page, root) == []
    assert sn.note_flags("# Handover\nUpdated: today\n", page, root) == ["no `Reconciled against:` line"]
    for version in (repo["before"][:9], "2000-01-01", "0123456789abc"):
        (flag,) = sn.note_flags(_note(version), page, root)
        assert f"reconciled against rules_in_force {version}, older than" in flag
    (flag,) = sn.note_flags(_note(repo["head"], f"- we still ask first ({OLD})\n"), page, root)
    assert flag == f"cites #715 {OLD}, SUPERSEDED BY #1093 {NEW}"
    assert sn.note_flags(_note(repo["head"], f"- {OLD} is superseded\n"), page, root) == []


def test_the_interim_note_is_flagged_and_the_template_note_is_not(repo: dict[str, Any]) -> None:
    """A Reconciled line without a rules_in_force version is stale."""
    root, page = repo["root"], sn.load_page(repo["root"])
    assert sn.note_flags(INTERIM, page, root) == ["the `Reconciled against:` line names no rules_in_force <sha|date>"]
    assert sn.note_flags(_note(repo["head"]), page, root) == []


def test_start_lines(repo: dict[str, Any]) -> None:
    """No note adds nothing; a note adds the reread line and its flags."""
    root, rel = repo["root"], ".claude/handover/seat.md"
    assert sn.start_lines(rel, root) == ""
    (root / ".claude" / "handover").mkdir(parents=True)
    (root / rel).write_text("# Handover\n")
    first, second = sn.start_lines(rel, root).split("\n")
    assert f"reread {rel} and {sn.RULES_REL.as_posix()} before your next step" in first
    assert second == "seat-notes: your note is stale: no `Reconciled against:` line"


def test_a_superseded_id_under_lessons_or_history_is_not_flagged(repo: dict[str, Any]) -> None:
    """The past sections may name a replaced rule; a current section may not."""
    root, page = repo["root"], sn.load_page(repo["root"])
    past = f"## Lessons\n- asked first ({OLD})\n### detail\n- {OLD}\n## History\n- {OLD}\n"
    assert sn.note_flags(_note(repo["head"], past), page, root) == []
    (flag,) = sn.note_flags(_note(repo["head"], past + f"## NOW\n- ask first ({OLD})\n"), page, root)
    assert flag.startswith(f"cites #715 {OLD}")


def test_check_reports_and_exits_zero(
        repo: dict[str, Any], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """`check` is report-only. It reads the test's own root, never the real notes."""
    root = repo["root"]
    (root / ".claude" / "handover").mkdir(parents=True)
    (root / ".claude" / "handover" / "rpg-designer.md").write_text("# Handover\n")
    monkeypatch.setattr(sn, "_REPO_ROOT", root)
    assert sn.main(["check"]) == 0
    assert capsys.readouterr().out == "rpg-designer: no `Reconciled against:` line\n"
