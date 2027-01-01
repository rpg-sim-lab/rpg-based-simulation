"""Tests for tools/delivery/pre_push_advisory_hook.py (TCK-20260924-DELIVERY-PRE-PUSH-ADVISORY).

One section per Acceptance Criterion, per agent-working/staging_artifacts/TCK-20260924-DELIVERY-PRE-PUSH-ADVISORY/
test_plan.md. Checks A/B use a FakeRunner; Check C (AC6) uses a real throwaway git repo, since a
faked-output fixture cannot prove the ancestor-vs-content distinction is real.
"""
import io
import json
import subprocess
from pathlib import Path

import pytest

from tools.delivery import pre_push_advisory_hook as hook
from tools.agent_working_paths import TICKETS


def _write_ticket(root: Path, ticket_id: str) -> Path:
    path = root / f"{ticket_id}.md"
    path.write_text(f"---\nticket_id: {ticket_id}\n---\n# {ticket_id}\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Controls (TCK-20261116-PRE-PUSH-ADVISORY-CHECKS-THE-PUSH-TARGET): the checks look at what is pushed.
# One repository, two worktrees: `a` holds a squash-merged branch `finished`, `b` a new branch `fresh`.
# ---------------------------------------------------------------------------

_FINISHED = "squash-merged and finished"
_UNSURE_NOTICE = "could not tell which directory and branch"


@pytest.fixture
def two_worktrees(tmp_path):
    repo, a, b = tmp_path / "repo", tmp_path / "a", tmp_path / "b"
    _init_repo(repo)
    _git(repo, "worktree", "add", "-q", "-b", "finished", str(a))
    (a / "f.txt").write_text("a\nb\n")
    _git(a, "commit", "-q", "-am", "work on the finished branch")
    (repo / "f.txt").write_text("a\nb\n")
    _git(repo, "commit", "-q", "-am", "squashed (#1)")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "worktree", "add", "-q", "-b", "fresh", str(b))
    (b / "n.txt").write_text("n\n")
    _git(b, "add", "n.txt")
    _git(b, "commit", "-q", "-m", "TCK-20260924-NOWHERE: new work")
    return a, b


def _advise(monkeypatch, capsys, cwd, command):
    """The hook's advisory text for `command` run by a session whose own directory is `cwd`."""
    monkeypatch.chdir(cwd)
    payload = {"tool_input": {"command": command}, "cwd": str(cwd)}
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(payload)))
    assert hook.main() == 0
    out = capsys.readouterr().out
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


@pytest.mark.parametrize("command", [
    "cd {b} && git push -u origin fresh",
    "cd {b}\ngit push",
    "git -C {b} push origin fresh",
    "cd {b} && H=$(git rev-parse HEAD); git push origin $H:refs/heads/fresh",
    "cd {b} && git commit --allow-empty -q -m \"$(cat <<'EOF'\nTCK-20260924-NOWHERE: it's (quoted)\nEOF\n)\" && git push 2>&1 | tail -3",
])
def test_control_the_incident_push_of_another_worktree_is_not_called_finished(two_worktrees, monkeypatch, capsys, command):
    a, b = two_worktrees
    text = _advise(monkeypatch, capsys, a, command.format(b=b))
    assert _FINISHED not in text and _UNSURE_NOTICE not in text
    assert "TCK-20260924-NOWHERE" in text  # the pushed worktree's own commit was checked


@pytest.mark.parametrize("command", [
    "cd {a} && git push",
    "git -C {a} push origin finished",
    "git push origin finished:refs/heads/other",
])
def test_control_pushing_the_finished_branch_from_elsewhere_is_reported(two_worktrees, monkeypatch, capsys, command):
    a, b = two_worktrees
    assert _FINISHED in _advise(monkeypatch, capsys, b, command.format(a=a))


def test_control_a_same_directory_push_behaves_as_before(two_worktrees, monkeypatch, capsys):
    a, b = two_worktrees
    assert _FINISHED in _advise(monkeypatch, capsys, a, "git push")
    assert _FINISHED not in _advise(monkeypatch, capsys, b, "git push")


@pytest.mark.parametrize("command", [
    'cd "$WT" && git push',
    "git -C $WT push",
    "bash -c 'git push'",
    "(cd {b} && git push)",
    "for d in x y; do git push; done",
    "git push origin fresh finished",
    "git push origin $H:refs/heads/x",
    "H=abc1234; git push origin $H:refs/heads/x",
    "git push && git -C {b} push",
    "cd /no/such/directory && git push",
])
def test_control_an_undeterminable_push_says_so_once_and_guesses_nothing(two_worktrees, monkeypatch, capsys, command):
    a, b = two_worktrees
    text = _advise(monkeypatch, capsys, a, command.format(b=b))
    assert text.count(_UNSURE_NOTICE) == 1 and len(text.splitlines()) == 1


@pytest.mark.parametrize("command", [
    "cat > note.md <<'E'\ncd /x && git push\nE",
    'echo "cd /x && git push"',
    "echo 'git push'",
    "ls  # then; git push",
    'grep -n "git commit\\|git push" file.py',
    "git stash push -m x",
    "git push origin --delete finished",
    "git push origin :finished",
    "echo 'unbalanced && git push",
])
def test_control_a_mention_or_a_delete_only_push_fires_nothing(two_worktrees, monkeypatch, capsys, command):
    a, _ = two_worktrees
    assert _advise(monkeypatch, capsys, a, command) == ""


def test_control_a_ticket_committed_on_the_pushed_ref_is_found_when_it_is_not_checked_out(two_worktrees, monkeypatch, capsys):
    a, b = two_worktrees
    (b / TICKETS).mkdir(parents=True)
    _write_ticket(b / TICKETS, "TCK-20260924-NOWHERE")
    _git(b, "add", str(TICKETS))
    _git(b, "commit", "-q", "-m", "TCK-20260924-NOWHERE: the ticket")
    assert "no ticket file exists" not in _advise(monkeypatch, capsys, a, "git push origin fresh:refs/heads/fresh")


class FakeRunner:
    def __init__(self, rules):
        self.rules = rules
        self.calls = []

    def __call__(self, cmd, timeout=30):
        self.calls.append(cmd)
        for predicate, result in self.rules:
            if predicate(cmd):
                return result
        raise AssertionError(f"no rule matched {cmd!r}")


def ok(stdout=""):
    return hook.CommandResult(0, stdout, "")


def fail():
    return hook.CommandResult(1, "", "error")


def _log_rule(lines):
    return (lambda cmd: cmd[:2] == ["git", "log"], ok("\n".join(lines) + ("\n" if lines else "")))


def _status_rule(lines):
    return (lambda cmd: cmd[:2] == ["git", "status"], ok("\n".join(lines) + ("\n" if lines else "")))


def _revlist_rule(count):
    return (lambda cmd: cmd[:2] == ["git", "rev-list"], ok(str(count) + "\n"))


def _ancestor_rule(is_ancestor):
    return (lambda cmd: cmd[:2] == ["git", "merge-base"], ok() if is_ancestor else fail())


def _diff_rule(matcher_extra, content):
    def predicate(cmd):
        return cmd[:2] == ["git", "diff"] and matcher_extra(cmd)
    return (predicate, ok(content))


# ---------------------------------------------------------------------------
# Matcher (Assumption 1's measured corpus shapes)
# ---------------------------------------------------------------------------

def test_matcher_regex_against_measured_corpus_shapes():
    real_shapes = [
        "git push",
        "git push origin main",
        "git push origin feature-branch",
        "cd /repo\ngit push origin main",
        "git status\ngit push",
        "git add -A && git commit -m x && git push origin main",
        "git commit -m x; git push",
    ]
    for shape in real_shapes:
        assert hook.is_git_push_command(shape), f"expected match: {shape!r}"

    false_positive = 'grep -n "git commit\\|git add\\|git push\\|git checkout" file.py'
    assert not hook.is_git_push_command(false_positive)


# ---------------------------------------------------------------------------
# AC1 — all-clear
# ---------------------------------------------------------------------------

def test_all_clear_yields_no_findings(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    _write_ticket(tickets_root, "TCK-20260924-EXAMPLE")
    runner = FakeRunner([
        _log_rule(["abc1234\tTCK-20260924-EXAMPLE: do the thing"]),
        _status_rule([]),
        _revlist_rule(0),
    ])
    findings = hook.run_all_checks(run_command=runner, tickets_root=tickets_root)
    assert findings == []


# ---------------------------------------------------------------------------
# AC2 / AC3 — commit subject checks
# ---------------------------------------------------------------------------

def test_commit_with_no_ticket_id_is_reported(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    runner = FakeRunner([_log_rule(["abc1234\tjust a fix, no ticket"])])
    findings = hook.check_commit_subjects(run_command=runner, tickets_root=tickets_root)
    assert len(findings) == 1
    assert "abc1234" in findings[0]
    assert "no ticket ID" in findings[0]


def test_commit_with_ticket_id_but_no_file_is_a_distinct_finding(tmp_path):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    runner = FakeRunner([_log_rule(["def5678\tTCK-20260924-GHOST: does not exist"])])
    findings = hook.check_commit_subjects(run_command=runner, tickets_root=tickets_root)
    assert len(findings) == 1
    assert "TCK-20260924-GHOST" in findings[0]
    assert "no ticket file exists" in findings[0]
    assert "no ticket ID" not in findings[0]


def test_ticket_moved_to_done_mid_branch_not_reported_missing(tmp_path):
    tickets_root = tmp_path / TICKETS
    done_dir = tickets_root / "done"
    done_dir.mkdir(parents=True)
    _write_ticket(done_dir, "TCK-20260924-MOVED")
    runner = FakeRunner([_log_rule(["aaa1111\tTCK-20260924-MOVED: closed mid-branch"])])
    findings = hook.check_commit_subjects(run_command=runner, tickets_root=tickets_root)
    assert findings == []


# ---------------------------------------------------------------------------
# AC5 — monitoring shard staged
# ---------------------------------------------------------------------------

def test_dirty_shard_is_reported():
    runner = FakeRunner([_status_rule([" M agent-working/agent-monitoring/data/2026-W39/tools.jsonl"])])
    findings = hook.check_monitoring_shard_staged(run_command=runner)
    assert len(findings) == 1
    assert "tools.jsonl" in findings[0]


def test_clean_shard_yields_no_finding():
    runner = FakeRunner([_status_rule([])])
    findings = hook.check_monitoring_shard_staged(run_command=runner)
    assert findings == []


# ---------------------------------------------------------------------------
# AC6 — squash-merged-and-finished (real throwaway git repo)
# ---------------------------------------------------------------------------

def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True, text=True, check=True)


def _init_repo(repo):
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    (repo / "f.txt").write_text("a\n")
    _git(repo, "add", "f.txt")
    _git(repo, "commit", "-q", "-m", "init")
    _git(repo, "branch", "-M", "main")


def test_squash_merged_finished_shape_detected(tmp_path):
    repo = tmp_path / "repo"
    _init_repo(repo)

    _git(repo, "checkout", "-q", "-b", "feature")
    (repo / "f.txt").write_text("a\nb\n")
    _git(repo, "add", "f.txt")
    _git(repo, "commit", "-q", "-m", "feature work")

    # Simulate the GitHub squash-merge: apply feature's content to main as ONE new commit, whose
    # parent is main's own prior tip -- feature's own commit is never an ancestor of this.
    _git(repo, "checkout", "-q", "main")
    _git(repo, "checkout", "-q", "feature", "--", "f.txt")
    _git(repo, "commit", "-q", "-m", "feature work (squashed) (#1)")

    # Simulate origin/main by making main itself the "remote" ref this hook compares against.
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")

    # Back on feature (still based on the OLD content), no-op commit -- content already in main,
    # but feature's own commits are not ancestors of main.
    _git(repo, "checkout", "-q", "feature")
    (repo / "g.txt").write_text("noop\n")
    _git(repo, "add", "g.txt")
    _git(repo, "commit", "-q", "-m", "trailing no-op commit")
    _git(repo, "rm", "-q", "g.txt")
    _git(repo, "commit", "-q", "-m", "revert the no-op, back to squashed content")

    def real_run(cmd, timeout=30):
        result = subprocess.run(["git", "-C", str(repo)] + cmd[1:], capture_output=True, text=True)
        return hook.CommandResult(result.returncode, result.stdout, result.stderr)

    findings = hook.check_squash_merged_finished(run_command=real_run, base_ref="origin/main")
    assert len(findings) == 1
    assert "squash-merged and finished" in findings[0]
    assert "fresh branch" in findings[0]


def test_branch_merely_behind_main_is_not_flagged(tmp_path):
    repo = tmp_path / "repo"
    _init_repo(repo)
    _git(repo, "checkout", "-q", "-b", "feature")
    (repo / "f.txt").write_text("a\nb\n")
    _git(repo, "add", "f.txt")
    _git(repo, "commit", "-q", "-m", "real new work")
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")

    def real_run(cmd, timeout=30):
        result = subprocess.run(["git", "-C", str(repo)] + cmd[1:], capture_output=True, text=True)
        return hook.CommandResult(result.returncode, result.stdout, result.stderr)

    findings = hook.check_squash_merged_finished(run_command=real_run, base_ref="origin/main")
    assert findings == []


# ---------------------------------------------------------------------------
# AC7 / AC8 — exit code and malformed input
# ---------------------------------------------------------------------------

def test_exit_code_zero_for_every_check_combination(tmp_path, monkeypatch):
    tickets_root = tmp_path / TICKETS
    tickets_root.mkdir(parents=True)
    runner = FakeRunner([
        _log_rule(["abc1234\tno ticket here"]),
        _status_rule([" M agent-working/agent-monitoring/data/2026-W39/tools.jsonl"]),
        _revlist_rule(0),
    ])
    findings = hook.run_all_checks(run_command=runner, tickets_root=tickets_root)
    assert len(findings) == 2  # commit + shard findings, no squash-finished finding (ahead=0)

    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"tool_input": {"command": "git push"}})))
    monkeypatch.setattr(hook, "run_all_checks", lambda: findings)
    exit_code = hook.main()
    assert exit_code == 0


def test_malformed_json_stdin_no_traceback(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    exit_code = hook.main()
    assert exit_code == 0
    assert capsys.readouterr().out == ""


def test_empty_stdin_no_traceback(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    exit_code = hook.main()
    assert exit_code == 0


def test_non_push_command_never_runs_checks(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"tool_input": {"command": "ls -la"}})))
    called = []
    monkeypatch.setattr(hook, "run_all_checks", lambda: called.append(True))
    exit_code = hook.main()
    assert exit_code == 0
    assert called == []


# ---------------------------------------------------------------------------
# Regression-prone paths
# ---------------------------------------------------------------------------

def test_detached_head_git_failure_degrades_to_no_finding():
    runner = FakeRunner([
        (lambda cmd: True, fail()),
    ])
    assert hook.check_commit_subjects(run_command=runner) == []
    assert hook.check_monitoring_shard_staged(run_command=runner) == []
    assert hook.check_squash_merged_finished(run_command=runner) == []


def test_settings_json_new_hook_appended_at_end_not_inserted():
    settings = json.loads(Path(".claude/settings.json").read_text(encoding="utf-8"))
    pre_tool_use = settings["hooks"]["PreToolUse"]
    # Count is 7: the M5B role guard (TCK-20261004-SESSION-LAYER-M5B-ROLE-CONDITIONAL-PRETOOLUSE-HOOK) is last, and
    # TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK (owner #1093 7884061139) removed the Agent-matcher entry, so
    # the pre-push hook is found by its command, not by position, and still sits before the role guard.
    assert len(pre_tool_use) == 7
    positions = [i for i, e in enumerate(pre_tool_use) if any("pre_push_advisory_hook.py" in h["command"] for h in e["hooks"])]
    assert len(positions) == 1
    entry = pre_tool_use[positions[0]]
    assert entry["matcher"] == "Bash"
    assert positions[0] < len(pre_tool_use) - 1
    assert "guard.py" in pre_tool_use[-1]["hooks"][0]["command"]


def test_settings_json_hooks_wiring_count_bumped():
    text = Path("tests/tools/test_settings_json_hooks_wiring.py").read_text(encoding="utf-8")
    assert 'len(settings["hooks"]["PreToolUse"]) == 7' in text  # 7 since the Agent-matcher hook was removed (#1093 7884061139)
    assert 'len(settings["hooks"]["PreToolUse"]) == 8' not in text


# ---------------------------------------------------------------------------
# Check E (the stale-registry advisory) is retired: docs/REGISTRY.yaml is an ignored local copy
# (TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2), so a docs push must not run the generator or say anything about it.
# ---------------------------------------------------------------------------

def test_a_docs_push_runs_no_registry_check_and_names_no_registry():
    calls = []

    def run(cmd, timeout=30):
        calls.append(cmd)
        if cmd[:2] == ["git", "diff"]:
            return ok("docs/guides/new_guide.md\ndocs/REGISTRY.yaml\n")
        return hook.CommandResult(2, "", "")  # the exit code the retired check read as "stale"

    findings = hook.run_all_checks(run)
    assert not any("generate_registry" in " ".join(map(str, c)) for c in calls)
    assert not any("make docs-registry" in f or "git add docs/REGISTRY.yaml" in f for f in findings)
    assert not hasattr(hook, "check_registry_fresh")


# TCK-20261112-REGISTRY-REGEN-SKIPPED-BY-A-STALE-HOOK-OR-AN-UNTRACKED-DOC — check F: the installed post-commit hook is stale

def _hook_runner(common_dir, script_text="#!/bin/bash\nnew\n"):
    def run(cmd, timeout=30):
        if cmd[:3] == ["git", "rev-parse", "--git-common-dir"]:
            return ok(f"{common_dir}\n")
        if cmd[:2] == ["git", "show"]:
            return ok(script_text)
        raise AssertionError(f"unexpected {cmd!r}")
    return run


def _install_hook(common_dir, text):
    path = common_dir / "hooks" / "post-commit"
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")


def test_check_f_warns_when_the_installed_post_commit_differs_from_the_script(tmp_path):
    _install_hook(tmp_path, "#!/bin/bash\nold copy\n")
    findings = hook.check_installed_post_commit_current(_hook_runner(tmp_path))
    assert len(findings) == 1 and "make install-hooks" in findings[0] and "post-commit" in findings[0]


def test_check_f_is_silent_for_an_identical_hook_or_no_hook_or_an_error(tmp_path):
    _install_hook(tmp_path, "#!/bin/bash\nnew\n")
    assert hook.check_installed_post_commit_current(_hook_runner(tmp_path)) == []
    assert hook.check_installed_post_commit_current(_hook_runner(tmp_path / "nowhere")) == []  # no hook installed
    assert hook.check_installed_post_commit_current(lambda cmd, timeout=30: hook.CommandResult(128, "", "no git")) == []
