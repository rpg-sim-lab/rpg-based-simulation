"""tools/sessions/settings_freshness.py and the launcher preflight (TCK-20261006-LIVE-SESSIONS-RUN-STALE-OR-NO-PROJECT-HOOKS).

Real git repositories; `origin/main` is simulated with `update-ref`, so nothing is fetched."""
from __future__ import annotations

import json
import os
import re as _re
import subprocess
import sys
from pathlib import Path

import pytest

REAL_ROOT = Path(__file__).resolve().parents[2]
if str(REAL_ROOT) not in sys.path:
    sys.path.insert(0, str(REAL_ROOT))

from tools.sessions import launch as ln  # noqa: E402
from tools.sessions import settings_freshness as sf  # noqa: E402
from tools.sessions import state as st  # noqa: E402

_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t", "PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/")}
GUARD = "python3 tools/sessions/guard.py"
SAMPLER = "python3 tools/agent-monitoring/manual_actions.py hook"


from tools.agent_working_paths import AGENT_MONITORING as MON  # noqa: E402


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True, env=_ENV)


def _settings(*commands: str) -> str:
    hooks = {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": c} for c in commands]}]}
    return json.dumps({"permissions": {}, "hooks": hooks}, indent=2)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "main"
    (r / ".claude" / "agents").mkdir(parents=True)
    git(tmp_path, "init", "-q", "-b", "main", str(r))
    (r / ".claude" / "settings.json").write_text(_settings(GUARD, SAMPLER))
    (r / ".claude" / "agents" / "a.md").write_text("agent a\n")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "init")
    git(r, "update-ref", "refs/remotes/origin/main", "HEAD")
    return r


def test_a_fresh_detached_worktree_matches(repo, tmp_path):
    wt = tmp_path / "fresh"
    git(repo, "worktree", "add", "-q", "--detach", str(wt), "origin/main")
    report = sf.check(wt)
    assert report.status == sf.OK and report.problems == [] and sf.main([str(wt)]) == 0


def test_a_missing_hook_is_reported_by_name(repo):
    (repo / ".claude" / "settings.json").write_text(_settings(GUARD))
    report = sf.check(repo)
    assert report.status == sf.MISMATCH and report.missing_hooks == [f"PreToolUse: {SAMPLER}"]
    assert sf.main([str(repo)]) == 1


def test_a_differing_or_missing_agent_file_is_a_mismatch(repo):
    (repo / ".claude" / "agents" / "a.md").write_text("changed\n")
    assert any("a.md differs" in p for p in sf.check(repo).problems)
    (repo / ".claude" / "agents" / "a.md").unlink()
    assert any("a.md is missing" in p for p in sf.check(repo).problems)


def test_a_worktree_whose_role_card_differs_is_refused_without_allow_stale(repo):
    card = repo / "tools" / "sessions" / "cards" / "session-x.md"
    card.parent.mkdir(parents=True)
    card.write_text("new card\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "card")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert ln.preflight(repo, allow_stale=False)[0] is True
    card.write_text("old card\n")
    go, lines = ln.preflight(repo, allow_stale=False)
    assert go is False and any("session-x.md differs" in line for line in lines)
    assert ln.preflight(repo, allow_stale=True)[0] is True


def test_outside_the_repo_is_a_mismatch_naming_the_symptoms(tmp_path):
    report = sf.check(tmp_path)
    assert report.status == sf.MISMATCH and not report.inside_repo
    assert "not found" in report.problems[0] and "unresolved" in report.problems[0]


def test_a_missing_ref_is_unknown_not_a_mismatch(tmp_path):
    r = tmp_path / "norefs"
    git(tmp_path, "init", "-q", "-b", "main", str(r))
    report = sf.check(r)
    assert report.status == sf.UNKNOWN and sf.main([str(r)]) == 2


def test_the_ref_is_read_without_writing_or_fetching(repo):
    before = git(repo, "status", "--porcelain").stdout
    sf.check(repo)
    assert git(repo, "status", "--porcelain").stdout == before


# ---- the launcher preflight --------------------------------------------------------------------

def _dry_run(repo, tmp_path, monkeypatch, *extra):
    monkeypatch.setattr(st, "state_root", lambda *_: tmp_path / "sr")
    monkeypatch.setattr(os, "execvpe", lambda *a, **k: pytest.fail("must not exec in a dry run"))
    return ln.main(["agent-working-implementer", "--dry-run", "--worktree", str(repo), *extra], root=REAL_ROOT)


def test_dry_run_against_a_stale_worktree_prints_the_mismatch_and_no_exec_line(repo, tmp_path, monkeypatch, capsys):
    (repo / ".claude" / "settings.json").write_text(_settings(GUARD))
    assert _dry_run(repo, tmp_path, monkeypatch) == ln.EXIT_REFUSED
    out = capsys.readouterr().out
    assert "STALE OR OUTSIDE THE REPO" in out and "missing hook" in out and "DRY RUN" not in out


def test_allow_stale_launches_a_stale_worktree(repo, tmp_path, monkeypatch, capsys):
    (repo / ".claude" / "settings.json").write_text(_settings(GUARD))
    assert _dry_run(repo, tmp_path, monkeypatch, "--allow-stale") == 0
    out = capsys.readouterr().out
    assert "--allow-stale" in out and "DRY RUN" in out


def test_a_fresh_worktree_launches_with_no_preflight_noise(repo, tmp_path, monkeypatch, capsys):
    assert _dry_run(repo, tmp_path, monkeypatch) == 0
    assert "STALE" not in capsys.readouterr().out


def test_allow_stale_never_launches_from_outside_the_repo(tmp_path):
    outside = tmp_path / "plain"
    outside.mkdir()
    go, lines = ln.preflight(outside, allow_stale=True)
    assert go is False and "not inside a git repository" in "\n".join(lines)


def test_an_unverifiable_ref_only_warns(tmp_path):
    r = tmp_path / "norefs"
    git(tmp_path, "init", "-q", "-b", "main", str(r))
    go, lines = ln.preflight(r, allow_stale=False)
    assert go is True and "could not be verified" in lines[-1]


# ---- TCK-20261015-SESSION-CODE-FRESHNESS-AT-SESSION-START ---------------------------------------------------

def _code_repo(repo):
    (repo / "tools" / "sessions").mkdir(parents=True)
    (repo / "registries").mkdir()
    (repo / "tools" / "sessions" / "session_start_hook.py").write_text("v1\n")
    (repo / "registries" / "session_roles.yaml").write_text("roles: v1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "session code v1")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    return repo


def _advance_origin(repo, tmp_path, name="hook.py"):
    """Move origin/main ahead by one commit that changes session code, without moving `repo`'s branch."""
    other = tmp_path / "other"
    git(repo, "worktree", "add", "-q", "--detach", str(other), "origin/main")
    (other / "tools" / "sessions" / "session_start_hook.py").write_text("v2\n")
    git(other, "commit", "-aq", "-m", "session code v2")
    git(repo, "update-ref", "refs/remotes/origin/main", git(other, "rev-parse", "HEAD").stdout.strip())
    git(repo, "worktree", "remove", "--force", str(other))


def test_a_current_worktree_has_no_stale_session_code_and_no_line(repo):
    _code_repo(repo)
    assert sf.stale_session_code(repo) == []
    assert sf.session_code_line(repo) == ""


def test_a_worktree_behind_origin_names_the_stale_files_in_one_line(repo, tmp_path):
    _code_repo(repo)
    _advance_origin(repo, tmp_path)
    assert sf.stale_session_code(repo) == ["tools/sessions/session_start_hook.py"]
    line = sf.session_code_line(repo)
    assert line.count("\n") == 0 and "STALE SESSION CODE" in line
    assert "tools/sessions/session_start_hook.py" in line and "Sync this worktree" in line


def test_a_branch_that_edits_session_code_itself_is_not_called_stale(repo):
    _code_repo(repo)
    (repo / "tools" / "sessions" / "session_start_hook.py").write_text("my own edit\n")
    git(repo, "commit", "-aq", "-m", "my edit")  # ahead of origin/main, never behind
    assert sf.stale_session_code(repo) == []


def test_no_origin_ref_or_no_repo_says_it_could_not_verify(repo, tmp_path):
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    assert sf.stale_session_code(repo) is None
    assert "could not verify" in sf.session_code_line(repo)
    assert sf.stale_session_code(tmp_path / "nowhere") is None


def test_a_crash_in_the_check_fails_open_and_says_so(repo, monkeypatch):
    monkeypatch.setattr(sf, "stale_session_code", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    assert "check failed (RuntimeError); not verified" in sf.session_code_line(repo)


def test_the_check_is_offline_and_fast(repo, tmp_path):
    import time
    _code_repo(repo)
    _advance_origin(repo, tmp_path)
    calls = []
    real = sf._git
    sf._git = lambda args, cwd, binary=False: (calls.append(args[0]), real(args, cwd, binary))[1]
    try:
        t0 = time.perf_counter()
        sf.session_code_line(repo)
        elapsed = time.perf_counter() - t0
    finally:
        sf._git = real
    assert not {"fetch", "pull", "ls-remote", "clone"} & set(calls) and len(calls) == 3
    assert elapsed < 2.0


# ---- TCK-20261016-TOOLS-HOOK-LOADED-AND-LATE-ROWS-FLUSH ------------------------------------------------------------

POST_HOOK = 'R=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; test -f "$R/tools/agent-monitoring/post_tool_hook.py" || exit 0; python3 "$R/tools/agent-monitoring/post_tool_hook.py"'


def _post_settings(*commands: str) -> str:
    hooks = {"PostToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": c} for c in commands]}]}
    return json.dumps({"hooks": hooks})


def _worktree(tmp_path, settings: str | None, script: bool) -> Path:
    r = tmp_path / "wt"
    (r / ".claude").mkdir(parents=True)
    git(r, "init", "-q")
    if settings is not None:
        (r / ".claude" / "settings.json").write_text(settings)
    if script:
        (r / "tools" / "agent-monitoring").mkdir(parents=True)
        (r / "tools" / "agent-monitoring" / "post_tool_hook.py").write_text("")
    return r


def test_a_worktree_with_the_monitoring_hook_gets_no_line(tmp_path):
    assert sf.monitoring_hook_line(_worktree(tmp_path, _post_settings(POST_HOOK), script=True)) == ""


def test_a_settings_file_without_the_post_tool_hook_gets_one_line(tmp_path):
    line = sf.monitoring_hook_line(_worktree(tmp_path, _post_settings("echo other"), script=True))
    assert line.startswith("monitoring: NO TOOL-ROW HOOK") and "no PostToolUse hook" in line and "\n" not in line


def test_a_pre_tool_use_mention_does_not_count_as_the_post_tool_hook(tmp_path):
    pre_only = json.dumps({"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": POST_HOOK}]}]}})
    assert "no PostToolUse hook" in sf.monitoring_hook_line(_worktree(tmp_path, pre_only, script=True))


def test_a_missing_hook_script_is_reported_because_the_command_skips_it_silently(tmp_path):
    line = sf.monitoring_hook_line(_worktree(tmp_path, _post_settings(POST_HOOK), script=False))
    assert "post_tool_hook.py is missing here" in line


def test_no_settings_file_and_not_a_repo_fail_open(tmp_path):
    assert "no PostToolUse hook" in sf.monitoring_hook_line(_worktree(tmp_path / "a", None, script=True))
    plain = tmp_path / "plain"
    plain.mkdir()
    assert sf.monitoring_hook_line(plain) == "" and sf.unstaged_tool_rows_line(plain) == ""


def _shard_repo(tmp_path) -> Path:
    r = tmp_path / "rows"
    old = r / MON / "data" / "2026-W41"
    old.mkdir(parents=True)
    (old / "seat.tools.jsonl").write_text('{"a":1}\n')
    git(r, "init", "-q")
    git(r, "add", "-A")
    git(r, "commit", "-qm", "base")
    return r


def test_tool_rows_left_uncommitted_in_an_older_week_are_counted(tmp_path):
    r = _shard_repo(tmp_path)
    assert sf.unstaged_tool_rows_line(r) == ""
    shard = r / MON / "data" / "2026-W41" / "seat.tools.jsonl"
    shard.write_text('{"a":1}\n{"a":2}\n{"a":3}\n')
    new = r / MON / "data" / "2026-W43"
    new.mkdir()
    (new / "seat.tools.jsonl").write_text('{"b":1}\n')
    line = sf.unstaged_tool_rows_line(r)
    assert "3 tool row(s) in 2 shard file(s) (2026-W41, 2026-W43)" in line and "not in any commit" in line


def test_staged_rows_are_not_reported_as_pending_once_committed(tmp_path):
    r = _shard_repo(tmp_path)
    shard = r / MON / "data" / "2026-W41" / "seat.tools.jsonl"
    shard.write_text('{"a":1}\n{"a":2}\n')
    git(r, "add", "-A")
    git(r, "commit", "-qm", "rows")
    assert sf.unstaged_tool_rows_line(r) == ""


# ---- TCK-20261219-MONITORING-TOOL-ROWS-STRANDED-OUTSIDE-LAUNCH-WORKTREE ------------------------------------------------
# Rows a seat writes while its Bash command `cd`s into another worktree sit there uncommitted; the launch-tree check
# never sees them. The seat's transcripts name that tree inside Bash command strings, never as a cwd.


def _seat_world(tmp_path, monkeypatch, tree_names=("engage-rejected",), mention=("engage-rejected",), session="s-seat"):
    """A launch repo, extra worktrees under tmp_path/wt, and a fake ~/.claude/projects dir holding one transcript."""
    r = _shard_repo(tmp_path)
    git(r, "config", "user.email", "t@example.com")
    git(r, "config", "user.name", "T")
    trees = {}
    for name in tree_names:
        wt = tmp_path / "wt" / name
        git(r, "worktree", "add", "-q", "-b", f"b-{name}", str(wt))
        trees[name] = wt
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    tdir = home / ".claude" / "projects" / _re.sub(r"[^A-Za-z0-9-]", "-", str(r))
    tdir.mkdir(parents=True)
    lines = [json.dumps({"cwd": str(r), "message": f"cd {trees[m]} && pytest"}) for m in mention]
    (tdir / f"{session}.jsonl").write_text("\n".join(lines) + "\n")
    return r, trees


def _dirty(tree, rel, rows):
    f = tree / MON / "data" / "2026-W51" / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("".join(json.dumps(row) + "\n" for row in rows))


def test_an_events_row_in_a_tree_named_in_a_bash_command_is_reported(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch)
    _dirty(trees["engage-rejected"], "x.events.jsonl", [{"phase": "Review"}, {"phase": "Review"}])
    lines = sf.unstaged_rows_other_trees(r)
    assert len(lines) == 1 and "2 row(s) in 1 file(s) (2026-W51)" in lines[0] and str(trees["engage-rejected"]) in lines[0]


def test_every_monitoring_file_kind_is_counted(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch)
    for rel in ("a.events.jsonl", "a.runs.jsonl", "governing_edits.jsonl", "manual_actions.jsonl", "a.context_over.jsonl"):
        _dirty(trees["engage-rejected"], rel, [{"k": 1}])
    assert "5 row(s) in 5 file(s)" in sf.unstaged_rows_other_trees(r)[0]


def test_a_tools_row_of_this_seat_counts_and_another_seats_does_not(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch, session="s-seat")
    _dirty(trees["engage-rejected"], "x.tools.jsonl", [{"session_id": "s-seat"}, {"session_id": "s-other"}])
    assert "1 row(s) in 1 file(s)" in sf.unstaged_rows_other_trees(r)[0]
    _dirty(trees["engage-rejected"], "x.tools.jsonl", [{"session_id": "s-other"}])
    assert sf.unstaged_rows_other_trees(r) == []


def test_a_previous_session_of_the_same_seat_counts(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch, session="s-new")
    home_dir = next((tmp_path / "home" / ".claude" / "projects").iterdir())
    (home_dir / "s-old.jsonl").write_text(json.dumps({"message": "ok"}) + "\n")
    _dirty(trees["engage-rejected"], "x.tools.jsonl", [{"session_id": "s-old"}])
    assert "1 row(s)" in sf.unstaged_rows_other_trees(r)[0]


def test_a_tree_no_transcript_names_gives_no_line(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch, tree_names=("engage-rejected", "other"), mention=("engage-rejected",))
    _dirty(trees["other"], "x.events.jsonl", [{"a": 1}])
    assert sf.unstaged_rows_other_trees(r) == []


def test_a_path_that_prefixes_another_tree_path_does_not_match(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch, tree_names=("engage", "engage-rejected"), mention=("engage-rejected",))
    _dirty(trees["engage"], "x.events.jsonl", [{"a": 1}])
    assert sf.unstaged_rows_other_trees(r) == []
    _dirty(trees["engage-rejected"], "x.events.jsonl", [{"a": 1}])
    assert len(sf.unstaged_rows_other_trees(r)) == 1


def test_nothing_dirty_or_no_transcripts_prints_nothing_and_a_non_repo_fails_open(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch)
    assert sf.unstaged_rows_other_trees(r) == []
    plain = tmp_path / "plain"
    plain.mkdir()
    assert sf.unstaged_rows_other_trees(plain) == []


def test_more_than_five_trees_print_five_lines_worst_first(tmp_path, monkeypatch):
    names = tuple(f"t{i}" for i in range(7))
    r, trees = _seat_world(tmp_path, monkeypatch, tree_names=names, mention=names)
    for i, n in enumerate(names):
        _dirty(trees[n], "x.events.jsonl", [{"a": j} for j in range(i + 1)])
    lines = sf.unstaged_rows_other_trees(r)
    assert len(lines) == 5 and lines[0].startswith("monitoring: 7 row(s)") and lines[-1].startswith("monitoring: 3 row(s)")


def test_an_exhausted_budget_prints_nothing(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch)
    _dirty(trees["engage-rejected"], "x.events.jsonl", [{"a": 1}])
    monkeypatch.setattr(sf, "_OTHER_TREE_BUDGET_S", -1.0)
    assert sf.unstaged_rows_other_trees(r) == []


def test_a_parent_tree_mentioned_only_as_the_front_of_the_launch_path_gives_no_line(tmp_path, monkeypatch):
    # the main checkout is a worktree whose path prefixes every launch tree path: it must not look like this seat's tree
    parent = tmp_path / "main"
    parent.mkdir()
    git(parent, "init", "-q")
    git(parent, "config", "user.email", "t@example.com")
    git(parent, "config", "user.name", "T")
    (parent / "f").write_text("x")
    git(parent, "add", "-A")
    git(parent, "commit", "-qm", "base")
    launch = parent / ".claude" / "worktrees" / "seat"
    git(parent, "worktree", "add", "-q", "-b", "seat", str(launch))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    tdir = tmp_path / "home" / ".claude" / "projects" / _re.sub(r"[^A-Za-z0-9-]", "-", str(launch))
    tdir.mkdir(parents=True)
    (tdir / "s.jsonl").write_text(json.dumps({"cwd": str(launch), "message": f"cat {launch}/x"}) + "\n")
    _dirty(parent, "x.events.jsonl", [{"a": 1}])
    assert sf.unstaged_rows_other_trees(launch) == []
    (tdir / "s.jsonl").write_text(json.dumps({"message": f"cd {parent} && ls"}) + "\n")
    assert len(sf.unstaged_rows_other_trees(launch)) == 1


def test_files_and_weeks_list_only_files_that_contributed_rows(tmp_path, monkeypatch):
    r, trees = _seat_world(tmp_path, monkeypatch, session="s-seat")
    _dirty(trees["engage-rejected"], "x.events.jsonl", [{"a": 1}])
    _dirty(trees["engage-rejected"], "x.tools.jsonl", [{"session_id": "s-other"}])
    assert "1 row(s) in 1 file(s)" in sf.unstaged_rows_other_trees(r)[0]
