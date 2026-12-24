"""TCK-20261220-MONITORING-ROWS-OUT-OF-GIT: the dual write of the hook-written kinds and the compare command."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(_REPO_ROOT / "tools" / "agent-monitoring"))

import monitoring_store as store  # noqa: E402
import monitoring_store_compare as compare_cmd  # noqa: E402
import writer  # noqa: E402

WEEK = "2026-W52"
SINCE = "2026-12-22T00:00:00Z"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.email=t@example.com", "-c", "user.name=t", *args], cwd=cwd, check=True,
                   capture_output=True)


@pytest.fixture
def clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """A repository and a second worktree of it, in the dual-write mode: (main checkout, worktree)."""
    monkeypatch.setattr(store, "MODE", "both")
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q")
    _git(main, "commit", "-q", "--allow-empty", "-m", "c")
    _git(main, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "wt")
    return main, tmp_path / "wt"


def _shard(checkout: Path, name: str) -> Path:
    target = checkout / AGENT_MONITORING / "data" / WEEK / name
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def _store_file(main: Path, name: str) -> Path:
    return main / ".git" / store.STORE_DIRNAME / "data" / WEEK / name


def _only_file(main: Path, kind: str) -> Path:
    return main / ".git" / store.STORE_DIRNAME / store.ONLY_DIRNAME / WEEK / f"{kind}.jsonl"


def _row(n: int, ts: str = "2026-12-22T01:00:00Z") -> str:
    return json.dumps({"ts": ts, "n": n})


@pytest.mark.parametrize("kind", store.MOVED_KINDS)
def test_every_moved_kind_is_written_to_git_and_to_the_shared_store(clone, kind):
    main, worktree = clone
    target = _shard(worktree, f"wt.{kind}.jsonl")
    assert writer.write_line(target, _row(1))
    assert target.read_text() == _row(1) + "\n"
    assert _store_file(main, target.name).read_text() == _row(1) + "\n"


@pytest.mark.parametrize("name", ["wt.runs.jsonl", "wt.events.jsonl", "wt.working_log.jsonl",
                                  "wt.gate_verdicts.jsonl", "tools.jsonl"])
def test_a_kind_that_stays_and_a_folded_week_file_are_not_mirrored(clone, name):
    main, worktree = clone
    assert writer.write_line(_shard(worktree, name), _row(1))
    assert not _store_file(main, name).exists()


def test_a_path_outside_a_checkout_is_not_mirrored(tmp_path):
    target = tmp_path / "data" / WEEK / "b.tools.jsonl"
    target.parent.mkdir(parents=True)
    assert store.targets(target) == (target, None)


def test_a_relative_shard_path_is_mirrored_from_the_working_directory(clone, monkeypatch):
    main, worktree = clone
    monkeypatch.chdir(worktree)
    _shard(worktree, "x")
    assert writer.write_lines(AGENT_MONITORING / "data" / WEEK / "wt.tools.jsonl", [_row(1), _row(2)])
    assert _store_file(main, "wt.tools.jsonl").read_text() == f"{_row(1)}\n{_row(2)}\n"


def test_an_unwritable_store_still_writes_the_git_row_and_reports_success(clone):
    main, worktree = clone
    (main / ".git" / store.STORE_DIRNAME).write_text("a file where the store directory should be")
    target = _shard(worktree, "wt.tools.jsonl")
    assert writer.write_line(target, _row(1))
    assert target.read_text() == _row(1) + "\n"
    assert "store_mirror" in (target.parent / ".writer_health.jsonl").read_text()


def test_the_shards_mode_writes_nothing_to_the_store(clone, monkeypatch):
    main, worktree = clone
    monkeypatch.setattr(store, "MODE", "shards")
    assert writer.write_line(_shard(worktree, "wt.tools.jsonl"), _row(1))
    assert not (main / ".git" / store.STORE_DIRNAME).exists()


def test_the_store_mode_writes_the_store_only(clone, monkeypatch):
    main, worktree = clone
    monkeypatch.setattr(store, "MODE", "store")
    target = _shard(worktree, "wt.tools.jsonl")
    assert writer.write_line(target, _row(1))
    assert not target.exists()
    assert not _store_file(main, target.name).exists()
    assert _only_file(main, "tools").read_text() == _row(1) + "\n"


def test_hook_written_rows_go_to_the_store_only_by_default():
    # read from the source: the `clone` fixture and other tests patch the attribute
    source = Path(store.__file__).read_text(encoding="utf-8")
    assert '\nMODE = "store"\n' in source and "store" in store.MODES


def _compare(main: Path, worktree: Path) -> dict:
    return compare_cmd.compare(main / ".git" / store.STORE_DIRNAME / "data", [main, worktree], SINCE)


def _table(main: Path, worktree: Path) -> dict:
    return {r["kind"]: r for r in _compare(main, worktree)["table"]}


def test_compare_is_equal_across_worktrees_after_dual_writes_and_keeps_duplicate_rows(clone):
    main, worktree = clone
    old = _shard(worktree, "wt.tools.jsonl")
    old.write_text(_row(0, "2026-12-21T00:00:00Z") + "\n")  # before the dual write reached the host
    for line in (_row(1), _row(1)):
        writer.write_line(old, line)
    writer.write_line(_shard(main, "main.tools.jsonl"), _row(2))
    tools = _table(main, worktree)["tools"]
    assert (tools["store"], tools["git"], tools["store_only"], tools["git_only"]) == (3, 3, 0, 0)


def test_compare_finds_rows_folded_into_the_weekly_file(clone):
    main, worktree = clone
    target = _shard(worktree, "wt.tools.jsonl")
    writer.write_line(target, _row(1))
    target.rename(target.parent / "tools.jsonl")
    tools = _table(main, worktree)["tools"]
    assert (tools["store_only"], tools["git_only"]) == (0, 0)


@pytest.mark.parametrize("side", ["store_only", "git_only"])
def test_compare_reports_a_row_on_one_side_only(clone, side):
    main, worktree = clone
    target = _shard(worktree, "wt.tools.jsonl")
    writer.write_line(target, _row(1))
    extra = _store_file(main, target.name) if side == "store_only" else target
    with extra.open("a") as handle:
        handle.write(_row(2) + "\n")
    assert _table(main, worktree)["tools"][side] == 1


def test_another_hosts_file_is_listed_apart_and_does_not_fail(clone):
    main, worktree = clone
    _shard(worktree, "other-host-branch.tools.jsonl").write_text(_row(1) + "\n" + _row(2) + "\n")
    result = _compare(main, worktree)
    assert result["differing"] == []
    assert result["elsewhere"] == [(WEEK, "other-host-branch.tools.jsonl", 2)]


def test_a_local_branch_the_store_never_got_is_a_difference(clone):
    main, worktree = clone
    _shard(worktree, "wt.tools.jsonl").write_text(_row(1) + "\n")  # `wt` is checked out; no store file
    result = _compare(main, worktree)
    assert result["differing"] == [(WEEK, "wt.tools.jsonl", 0, 1)] and result["elsewhere"] == []


def test_weeks_that_end_before_since_are_not_read(clone):
    main, worktree = clone
    old = worktree / AGENT_MONITORING / "data" / "2026-W48" / "wt.tools.jsonl"
    old.parent.mkdir(parents=True)
    old.write_text(_row(1) + "\n")  # a row dated in range: only the folder says it is old
    result = _compare(main, worktree)
    assert result["differing"] == [] and result["elsewhere"] == []


def test_a_folded_week_in_range_is_reported(clone):
    main, worktree = clone
    target = _shard(worktree, "wt.tools.jsonl")
    writer.write_line(target, _row(1))
    assert _compare(main, worktree)["folded"] == []
    target.rename(target.parent / "tools.jsonl")
    assert _compare(main, worktree)["folded"] == [(WEEK, "tools")]


def test_the_command_renders_the_same_retro_from_both_sides_and_exits_on_a_difference(clone, monkeypatch, capsys):
    main, worktree = clone
    target = _shard(worktree, "wt.tools.jsonl")
    writer.write_line(target, json.dumps({"ts": "2026-12-22T01:00:00Z", "tool": "Bash", "run_id": None,
                                          "input_summary": "ls", "session_id": "s"}))
    writer.write_line(_shard(worktree, "wt.manual_actions.jsonl"),
                      json.dumps({"ts": "2026-12-22T01:00:00Z", "category": "manual_wake", "session_id": "s"}))
    monkeypatch.setattr(compare_cmd, "_REPO_ROOT", worktree)
    assert compare_cmd.main(["--since", SINCE, "--week", WEEK]) == 0
    out = capsys.readouterr().out
    assert f"retro {WEEK}: identical" in out and "store: " in out
    assert "not written by the store on this host: 0 files, 0 rows" in out
    with target.open("a") as handle:
        handle.write(_row(9) + "\n")
    assert compare_cmd.main(["--since", SINCE]) == 1
    assert f"differs: {WEEK}/wt.tools.jsonl store_only=0 git_only=1" in capsys.readouterr().out


def _commit_and_switch_away(worktree: Path) -> None:
    _git(worktree, "add", "-A")
    _git(worktree, "commit", "-q", "-m", "rows")
    _git(worktree, "switch", "-q", "-c", "later", "HEAD~1")


@pytest.mark.parametrize("folded", [False, True])
def test_a_row_committed_on_a_branch_no_worktree_has_checked_out_is_listed_apart(clone, monkeypatch, capsys, folded):
    main, worktree = clone
    target = _shard(worktree, "wt.tools.jsonl")
    writer.write_line(target, _row(1))
    if folded:
        target.rename(target.parent / "tools.jsonl")
    _commit_and_switch_away(worktree)
    result = _compare(main, worktree)
    assert result["differing"] == []
    assert result["on_refs"] == [(WEEK, "wt.tools.jsonl", 1, "refs/heads/wt")]
    assert _table(main, worktree)["tools"]["git"] == 1
    monkeypatch.setattr(compare_cmd, "_REPO_ROOT", worktree)
    assert compare_cmd.main(["--since", SINCE]) == 0
    assert f"  {WEEK}/wt.tools.jsonl rows=1 ref=refs/heads/wt" in capsys.readouterr().out


def test_a_store_row_on_no_ref_stays_store_only(clone, monkeypatch):
    main, worktree = clone
    target = _shard(worktree, "wt.tools.jsonl")
    writer.write_line(target, _row(1))
    _commit_and_switch_away(worktree)
    with _store_file(main, target.name).open("a") as handle:
        handle.write(_row(2) + "\n")
    assert _table(main, worktree)["tools"]["store_only"] == 1
    monkeypatch.setattr(compare_cmd, "_REPO_ROOT", worktree)
    assert compare_cmd.main(["--since", SINCE]) == 1


def test_a_row_held_twice_in_the_store_and_once_on_a_ref_leaves_one_store_only(clone):
    main, worktree = clone
    target = _shard(worktree, "wt.tools.jsonl")
    writer.write_line(target, _row(1))
    _commit_and_switch_away(worktree)
    with _store_file(main, target.name).open("a") as handle:
        handle.write(_row(1) + "\n")
    tools = _table(main, worktree)["tools"]
    assert (tools["store"], tools["git"], tools["store_only"]) == (2, 1, 1)


def test_a_checked_out_row_is_not_counted_again_from_its_ref(clone, monkeypatch):
    main, worktree = clone
    target = _shard(worktree, "wt.tools.jsonl")
    writer.write_line(target, _row(1))
    with _store_file(main, target.name).open("a") as handle:
        handle.write(_row(1) + "\n")
    monkeypatch.setattr(compare_cmd, "_REPO_ROOT", worktree)
    for commit in (False, True):
        if commit:
            _git(worktree, "add", "-A")
            _git(worktree, "commit", "-q", "-m", "rows")
        tools = _table(main, worktree)["tools"]
        assert (tools["git"], tools["store_only"]) == (1, 1), commit
        assert compare_cmd.main(["--since", SINCE]) == 1
