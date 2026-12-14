"""Tests for tools/delivery/merge_ready.py (TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND).

A fake runner answers exact commands and records every argv; one real temporary git repo covers the own-diff hash,
which depends on git's pathspec behaviour. No network, no gh, no src import.
"""
import json
import subprocess

import pytest

from tools.agent_working_paths import AGENT_MONITORING
from tools.delivery import merge_ready, verify_record
from tools.delivery.pr_status import CommandResult

HEAD, APPROVED, TREE = "a" * 40, "b" * 40, "c" * 40
PR = "12"
BRANCH = "br"
SHARD = (AGENT_MONITORING / "data" / "2026-W51" / "x.tools.jsonl").as_posix()
MERGE_TREE = f"git -C . -c {merge_ready.TEXT_MERGE_DRIVER_FLAG} merge-tree --write-tree origin/main "
DIFF = "git diff --full-index --no-color --no-ext-diff --no-textconv origin/main...{} -- " + " ".join(
    merge_ready.OWN_DIFF_PATHSPECS)


def ok(out=""):
    return CommandResult(0, out, "")


def fail(code=1, err="boom"):
    return CommandResult(code, "", err)


def pr_view(**overrides):
    body = {"number": int(PR), "state": "OPEN", "isDraft": False, "headRefOid": HEAD, "headRefName": BRANCH,
            "baseRefName": "main", "body": "## Problem\nplain text"}
    return ok(json.dumps({**body, **overrides}))


class Fake:
    """Answers the exact joined command; anything unlisted fails, so a stray command is visible."""

    def __init__(self, answers=None):
        self.answers = {**self.defaults(), **(answers or {})}
        self.calls = []

    @staticmethod
    def defaults():
        return {
            f"gh pr view {PR} --json {merge_ready.PR_FIELDS}": pr_view(),
            f"git fetch -q origin main {BRANCH}": ok(),
            f"git ls-remote origin refs/heads/{BRANCH}": ok(f"{HEAD}\trefs/heads/{BRANCH}\n"),
            "git -C . rev-parse origin/main": ok("d" * 40 + "\n"),
            f"git -C . rev-list --left-right --count origin/main...{HEAD}": ok("2\t3\n"),
            MERGE_TREE + HEAD: ok(TREE + "\n"),
            f"git -C . rev-parse {HEAD}^{{tree}}": ok(TREE + "\n"),
            DIFF.format(APPROVED): ok("diff --git a/tools/a.py b/tools/a.py\n+1\n"),
            DIFF.format(HEAD): ok("diff --git a/tools/a.py b/tools/a.py\n+1\n"),
            f"git diff --name-only {APPROVED} {HEAD}": ok(f"{SHARD}\n"),
            f"git diff --name-only origin/main...{HEAD}": ok("tools/a.py\n"),
            f"gh pr list --base {BRANCH} --state open --json number": ok("[]"),
        }

    def __call__(self, cmd, timeout=30):
        self.calls.append(list(cmd))
        return self.answers.get(" ".join(cmd), fail(1, f"unexpected command {cmd!r}"))


@pytest.fixture
def green(monkeypatch):
    """CI is pr_status's job and is tested there; here it answers one verdict, set per test."""
    status = {"verdict": "GREEN", "head_sha": HEAD, "reason": "all passed"}
    monkeypatch.setattr(merge_ready, "compute_pr_status", lambda pr, run_command: dict(status))
    return status


def run_main(capsys, fake, *extra):
    code = merge_ready.main(["--pr", PR, *extra], run_command=fake)
    return code, capsys.readouterr().out.splitlines()


def test_ready_prints_the_pinned_command_and_never_merges(capsys, green):
    fake = Fake()
    code, out = run_main(capsys, fake, "--approved-head", APPROVED)
    assert code == 0, out
    assert out[-2] == "VERDICT: READY"
    assert out[-1] == f"gh pr merge {PR} --squash --match-head-commit {HEAD}"
    assert [line.split(":")[0] for line in out[:-2]] == [
        "pr", "head", "ci", "ahead-behind", "merge-tree", "since-approved", "stacked", "body", "owner-text"]
    assert f"files changed since {APPROVED}: {SHARD}" in out[5]
    assert not any(c[:3] == ["gh", "pr", "merge"] for c in fake.calls)


def test_without_approved_head_the_check_is_information(capsys, green):
    code, out = run_main(capsys, Fake())
    assert code == 0
    assert "since-approved: INFO - not checked (no --approved-head)" in out


@pytest.mark.parametrize("key, result, failed", [
    (f"gh pr view {PR} --json {merge_ready.PR_FIELDS}", pr_view(state="MERGED"), "pr"),
    (f"gh pr view {PR} --json {merge_ready.PR_FIELDS}", pr_view(isDraft=True), "pr"),
    (f"gh pr view {PR} --json {merge_ready.PR_FIELDS}", pr_view(baseRefName="other"), "pr"),
    (f"git ls-remote origin refs/heads/{BRANCH}", ok(f"{APPROVED}\trefs/heads/{BRANCH}\n"), "head"),
    (f"git ls-remote origin refs/heads/{BRANCH}", ok(""), "head"),
    (f"git ls-remote origin refs/heads/{BRANCH}", fail(), "head"),
    (MERGE_TREE + HEAD,
     CommandResult(1, f"{TREE}\n100644 {'e' * 40} 1\tdocs/x.md\n", ""), "merge-tree"),
    (MERGE_TREE + HEAD, fail(128), "merge-tree"),
    (DIFF.format(HEAD), ok("diff --git a/tools/a.py b/tools/a.py\n+2\n"), "since-approved"),
    (DIFF.format(APPROVED), fail(128), "since-approved"),
    (f"gh pr list --base {BRANCH} --state open --json number", ok('[{"number": 13}]'), "stacked"),
    (f"gh pr list --base {BRANCH} --state open --json number", fail(), "stacked"),
    (f"gh pr view {PR} --json {merge_ready.PR_FIELDS}",
     pr_view(body="https://claude.ai/code/session_01abc"), "body"),
])
def test_each_failing_check_alone_is_not_ready_and_named(capsys, green, key, result, failed):
    code, out = run_main(capsys, Fake({key: result}), "--approved-head", APPROVED)
    assert code == 1, out
    assert out[-1] == f"VERDICT: NOT READY ({failed})"


def test_a_short_head_sha_fails_and_prints_no_command(capsys, green):
    short = HEAD[:12]
    green["head_sha"] = short
    fake = Fake({f"gh pr view {PR} --json {merge_ready.PR_FIELDS}": pr_view(headRefOid=short),
                 f"git ls-remote origin refs/heads/{BRANCH}": ok(f"{short}\trefs/heads/{BRANCH}\n")})
    code, out = run_main(capsys, fake)
    assert code == 1
    assert out[-1].startswith("VERDICT: NOT READY (head, merge-tree)")


@pytest.mark.parametrize("verdict", ["PENDING", "FAILING", "ABSENT", "UNKNOWN"])
def test_every_non_green_ci_verdict_fails(capsys, green, verdict):
    green["verdict"] = verdict
    code, out = run_main(capsys, Fake())
    assert code == 1
    assert out[2].startswith(f"ci: FAIL - {verdict}")
    assert out[-1] == "VERDICT: NOT READY (ci)"


def test_green_for_another_sha_fails(capsys, green):
    green["head_sha"] = APPROVED
    code, out = run_main(capsys, Fake())
    assert code == 1 and out[-1] == "VERDICT: NOT READY (ci)"


def test_a_gh_failure_inside_pr_status_is_not_ready(capsys):
    """The real compute_pr_status with a runner that cannot answer its calls."""
    code, out = run_main(capsys, Fake())
    assert code == 1
    assert out[2].startswith("ci: FAIL - UNKNOWN")


def test_a_failed_fetch_never_compares_with_an_old_base(capsys, green):
    fake = Fake({f"git fetch -q origin main {BRANCH}": fail(128)})
    code, out = run_main(capsys, fake, "--approved-head", APPROVED)
    assert code == 1
    assert out[-1] == "VERDICT: NOT READY (merge-tree, since-approved)"
    assert not any("merge-tree" in c or c[:2] == ["git", "diff"] for c in fake.calls)


def test_behind_main_and_owner_text_never_change_the_verdict(capsys, green):
    fake = Fake({f"git diff --name-only origin/main...{HEAD}": ok("CLAUDE.md\ntools/a.py\n"),
                 f"git -C . rev-list --left-right --count origin/main...{HEAD}": ok("40\t1\n")})
    code, out = run_main(capsys, fake)
    assert code == 0
    assert "ahead-behind: INFO - 40 behind and 1 ahead of origin/main" in out
    assert out[-2] == ("VERDICT: READY; owner-text files: CLAUDE.md; cite the owner's #1093 comment id in the merge ask")


def test_unreadable_pr_and_usage_errors_exit_2(capsys):
    assert merge_ready.main(["--pr", PR], run_command=Fake({
        f"gh pr view {PR} --json {merge_ready.PR_FIELDS}": fail()})) == 2
    assert "error:" in capsys.readouterr().err
    for argv in ([], ["--pr", PR, "--approved-head", "abc"], ["--own-diff-hash", "x", "y", "--approved-head", HEAD]):
        with pytest.raises(SystemExit) as exit_info:
            merge_ready.main(argv, run_command=Fake())
        assert exit_info.value.code == 2


def test_own_diff_hash_in_a_real_repo(tmp_path, monkeypatch, capsys):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", *args],
                       cwd=tmp_path, check=True, capture_output=True)

    def commit(path, text):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text)
        git("add", path)
        git("commit", "-q", "-m", path)

    def digest():
        assert merge_ready.main(["--own-diff-hash", "main", "work"]) == 0
        return capsys.readouterr().out.strip()

    git("init", "-q", "-b", "main")
    commit("tools/a.py", b"one\r\n")
    git("switch", "-q", "-c", "work")
    commit("tools/b.py", b"own\n")
    monkeypatch.chdir(tmp_path)
    first = digest()
    assert len(first) == 64

    commit("docs/REGISTRY.yaml", b"r\n")
    commit(SHARD, b"{}\n")
    assert digest() == first

    git("switch", "-q", "main")
    commit("tools/other.py", b"from main\n")
    git("switch", "-q", "work")
    git("merge", "-q", "--no-edit", "main")
    assert digest() == first

    commit("tools/b.py", b"own\r\n")  # only the line ending differs
    second = digest()
    assert second != first

    # From a subfolder: the same hash, and a change outside that folder still counts.
    monkeypatch.chdir(tmp_path / "tools")
    assert digest() == second
    commit("src/c.py", b"outside the subfolder\n")
    assert digest() != second


@pytest.mark.parametrize("main_text, expected", [
    (b"main\nb\nc\nd\ne\n", 0),  # main changed the first line, the branch the last: the text merges cleanly
    (b"a\nb\nc\nd\nmain\n", 1),  # both changed the last line: a real conflict
])
def test_registry_merge_in_a_real_repo(tmp_path, monkeypatch, capsys, green, main_text, expected):
    def git(*args):
        done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", *args],
                              cwd=tmp_path, check=True, capture_output=True, text=True)
        return done.stdout.strip()

    def commit(path, text):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text)
        git("add", path)
        git("commit", "-q", "-m", path)

    git("init", "-q", "-b", "main")
    commit(".gitattributes", b"docs/REGISTRY.yaml merge=registry-regen\n")
    commit("docs/REGISTRY.yaml", b"a\nb\nc\nd\ne\n")
    git("switch", "-q", "-c", "work")
    commit("docs/REGISTRY.yaml", b"a\nb\nc\nd\nwork\n")
    head = git("rev-parse", "HEAD")
    git("switch", "-q", "main")
    commit("docs/REGISTRY.yaml", main_text)
    git("update-ref", "refs/remotes/origin/main", "main")
    git("switch", "-q", "work")
    monkeypatch.chdir(tmp_path)
    green["head_sha"] = head

    fake = Fake({f"gh pr view {PR} --json {merge_ready.PR_FIELDS}": pr_view(headRefOid=head),
                 f"git ls-remote origin refs/heads/{BRANCH}": ok(f"{head}\trefs/heads/{BRANCH}\n"),
                 f"git -C . rev-list --left-right --count origin/main...{head}": ok("1\t1\n"),
                 f"git diff --name-only origin/main...{head}": ok("docs/REGISTRY.yaml\n")})

    def run(cmd, timeout=30):
        """Real git for the merge itself; the fake for everything that would leave the machine."""
        real = "merge-tree" in cmd or cmd[-1].endswith("^{tree}")
        return merge_ready.run_bytes_exact(cmd) if real else fake(cmd)

    code, out = run_main(capsys, run)
    assert code == expected, out
    assert ("VERDICT: READY" in out) == (expected == 0)
    if expected:
        assert out[-1] == "VERDICT: NOT READY (merge-tree)"
    # The control: the empty driver calls both cases conflicted.
    line = verify_record.merge_tree_line(merge_ready.run_bytes_exact,
                                         verify_record.Options(head=head, base="origin/main"))
    assert "CONFLICTS" in line.text


def test_an_empty_own_diff_is_an_error_not_a_hash(capsys, green):
    """Two empty diffs hash alike, which would read as "unchanged"."""
    empty = {DIFF.format(APPROVED): ok(""), DIFF.format(HEAD): ok("")}
    code, out = run_main(capsys, Fake(empty), "--approved-head", APPROVED)
    assert code == 1
    assert "since-approved: FAIL - NOT CHECKED: own diff is empty" in out
    assert out[-1] == "VERDICT: NOT READY (since-approved)"
    assert merge_ready.main(["--own-diff-hash", "origin/main", HEAD], run_command=Fake(empty)) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "own diff is empty" in captured.err
