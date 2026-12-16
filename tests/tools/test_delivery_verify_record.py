"""Tests for tools/delivery/verify_record.py (TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK).

A fake runner answers exact commands and records every argv; one real temporary git repo covers merge-tree, the
read-only check and the real porcelain. No network, no gh, no src import.
"""
import hashlib
import subprocess
from pathlib import Path

import pytest

from tools.delivery import verify_record
from tools.delivery.pr_status import CommandResult

HEAD, BASE, TREE, PARENT = "a" * 40, "b" * 40, "c" * 40, "d" * 40
WT = "/w"
SHARD = "agent-working/agent-monitoring/data/2026-W50/x.tools.jsonl"
CONFLICT_ROWS = "".join(f"100644 {stage * 40} {stage}\tdocs/REGISTRY.yaml\n" for stage in "123")
MERGE_TREE = ["git", "-C", WT, "-c", "merge.registry-regen.driver=git merge-file %A %O %B", "merge-tree", "--write-tree", "origin/main", HEAD]


def ok(out=""):
    return CommandResult(0, out, "")


def fail(code=1, err="boom"):
    return CommandResult(code, "", err)


class Fake:
    """Answers the exact joined command; anything unlisted fails, so a stray command is visible."""

    def __init__(self, answers=None):
        self.answers = {**self.defaults(), **(answers or {})}
        self.calls = []

    @staticmethod
    def defaults():
        g = f"git -C {WT} "
        return {
            g + "rev-parse HEAD": ok(HEAD + "\n"),
            g + f"rev-list --parents -n 1 {HEAD}": ok(f"{HEAD} {PARENT}\n"),
            g + "status --porcelain": ok(""),
            g + "rev-parse origin/main": ok(BASE + "\n"),
            g + f"rev-list --left-right --count origin/main...{HEAD}": ok("0\t3\n"),
            g + f"merge-base --is-ancestor origin/main {HEAD}": ok(),
            " ".join(MERGE_TREE): ok(TREE + "\n"),
            g + f"rev-parse {HEAD}^{{tree}}": ok(TREE + "\n"),
            g + f"diff --numstat origin/main...{HEAD}": ok("5\t2\tsrc/a.py\n3\t0\tdocs/x.md\n"),
            g + "ls-remote origin refs/heads/br": ok(f"{HEAD}\trefs/heads/br\n"),
            "gh pr list --head br --state all --json number,state,headRefOid,baseRefName": ok("[]"),
            "gh pr list --base br --state all --json number,state,headRefName,headRefOid": ok("[]"),
        }

    def __call__(self, cmd, timeout=30):
        self.calls.append(list(cmd))
        return self.answers.get(" ".join(cmd), fail(1, f"unexpected command {cmd!r}"))


def opts(**kw):
    return verify_record.Options(head=HEAD, worktree=WT, **kw)


def text_of(lines):
    return verify_record.render(lines)


def line_with(lines, needle):
    return next(line for line in lines if needle in line.text)


def test_a_match_prints_the_head_parents_and_exits_0(capsys):
    fake = Fake()
    code = verify_record.main(["--head", HEAD, "--worktree", WT], run_command=fake, has_gh=False)
    out = capsys.readouterr().out
    assert code == 0
    assert f"HEAD == {HEAD} (executed: git -C {WT} rev-parse HEAD)" in out
    assert f"parents of {HEAD}: {PARENT} (1)" in out
    assert "merge-tree clean" in out and "equals the head tree" in out


def test_a_mismatch_is_reported_and_is_not_an_exit_failure(capsys):
    fake = Fake({f"git -C {WT} rev-parse HEAD": ok("e" * 40 + "\n")})
    code = verify_record.main(["--head", HEAD, "--worktree", WT], run_command=fake, has_gh=False)
    assert code == 0
    assert f"MISMATCH: worktree HEAD is {'e' * 40}, expected {HEAD}" in capsys.readouterr().out


def test_a_dirty_tree_is_counted_and_monitoring_shards_are_counted_apart():
    porcelain = f" M src/a.py\n?? new.txt\n M {SHARD}\n?? {SHARD}.new\n"
    line = verify_record.porcelain_line(Fake({f"git -C {WT} status --porcelain": ok(porcelain)}), opts())
    assert line.text.startswith("porcelain not clean: 1 tracked-modified, 1 untracked; monitoring shards counted apart: 1 tracked-modified, 1 untracked")


def test_shards_alone_do_not_make_the_tree_dirty():
    line = verify_record.porcelain_line(Fake({f"git -C {WT} status --porcelain": ok(f" M {SHARD}\n")}), opts())
    assert line.text.startswith("porcelain clean: 0 tracked-modified, 0 untracked; monitoring shards counted apart: 1 tracked-modified")


def test_a_registry_conflict_shows_its_path_and_the_first_stderr_line():
    stderr = "error: cannot run : No such file or directory\nerror: second line\n"
    fake = Fake({" ".join(MERGE_TREE): CommandResult(1, f"{TREE}\n{CONFLICT_ROWS}\nAuto-merging docs/REGISTRY.yaml\n", stderr)})
    line = verify_record.merge_tree_line(fake, opts())
    assert "merge-tree CONFLICTS in 1 path(s): docs/REGISTRY.yaml" in line.text
    assert "stderr: error: cannot run : No such file or directory" in line.text and "second line" not in line.text
    assert line.ok


def test_a_clean_merge_says_the_trees_are_equal_and_has_no_stderr_note():
    line = verify_record.merge_tree_line(Fake(), opts())
    assert "result tree " + TREE + " equals the head tree: nothing new to merge" in line.text
    assert "stderr" not in line.text


def test_a_clean_merge_with_a_different_tree_says_so():
    fake = Fake({f"git -C {WT} rev-parse {HEAD}^{{tree}}": ok("f" * 40 + "\n")})
    assert f"differs from the head tree {'f' * 40}" in verify_record.merge_tree_line(fake, opts()).text


def test_the_merge_tree_command_is_exact_and_keeps_the_empty_driver_flag():
    fake = Fake()
    verify_record.build_block(opts(), fake)
    assert MERGE_TREE in fake.calls


def test_the_base_line_names_the_resolved_sha_and_ancestry_both_ways():
    lines = verify_record.base_lines(Fake(), opts())
    assert f"base origin/main is {BASE} (local ref, not fetched)" in lines[0].text and "0 behind and 3 ahead" in lines[1].text
    assert "is an ancestor of the head" in verify_record.ancestry_line(Fake(), opts()).text
    no = Fake({f"git -C {WT} merge-base --is-ancestor origin/main {HEAD}": fail(1, "")})
    assert "is NOT an ancestor of the head" in verify_record.ancestry_line(no, opts()).text
    bad = Fake({f"git -C {WT} merge-base --is-ancestor origin/main {HEAD}": fail(128, "fatal")})
    assert not verify_record.ancestry_line(bad, opts()).ok


def test_the_src_diff_counts_and_the_top_level_groups():
    numstat = f"5\t2\tsrc/a.py\n-\t-\tsrc/img.bin\n3\t0\tdocs/x.md\n1\t1\t{SHARD}\n2\t2\ttop.md\n"
    lines = verify_record.diff_lines(Fake({f"git -C {WT} diff --numstat origin/main...{HEAD}": ok(numstat)}), opts())
    assert "src/ diff vs origin/main: 2 file(s), +5/-2" in lines[0].text
    assert "(5 in all): (excluded) 1, (root) 1, docs/ 1, src/ 2" in lines[1].text


@pytest.mark.parametrize("head", ["abc1234", "a" * 39, "g" * 40, "A" * 40, "a" * 41])
def test_a_short_or_malformed_head_is_refused_before_any_command_runs(head):
    fake = Fake()
    with pytest.raises(SystemExit) as exc:
        verify_record.main(["--head", head], run_command=fake, has_gh=False)
    assert exc.value.code == 2 and fake.calls == []


def test_absent_and_present_paths(tmp_path):
    (tmp_path / "here.txt").write_text("x", encoding="utf-8")
    lines = verify_record.absent_lines(verify_record.Options(head=HEAD, worktree=str(tmp_path), absents=("gone.txt", "here.txt")))
    assert lines[0].text.startswith("ABSENT: gone.txt") and lines[1].text.startswith("PRESENT: here.txt")
    assert all(line.ok for line in lines)


def test_no_remote_branch():
    fake = Fake({f"git -C {WT} ls-remote origin refs/heads/br": ok("")})
    lines = verify_record.remote_lines(fake, opts(branch="br", has_gh=False))
    assert "no remote branch origin/br" in lines[0].text


def test_a_remote_branch_at_the_head_and_one_that_differs():
    assert "which equals the head" in verify_record.remote_lines(Fake(), opts(branch="br", has_gh=False))[0].text
    other = Fake({f"git -C {WT} ls-remote origin refs/heads/br": ok(f"{'9' * 40}\trefs/heads/br\n")})
    assert "which differs from the head" in verify_record.remote_lines(other, opts(branch="br", has_gh=False))[0].text


def test_a_failed_ls_remote_is_not_read_as_no_remote_branch(capsys):
    fake = Fake({f"git -C {WT} ls-remote origin refs/heads/br": fail(128, "could not read")})
    code = verify_record.main(["--head", HEAD, "--worktree", WT, "--branch", "br"], run_command=fake, has_gh=False)
    out = capsys.readouterr().out
    assert code == 1 and "NOT CHECKED" in out and "no remote branch" not in out


def test_a_missing_gh_is_not_checked_and_does_not_change_the_exit(capsys):
    fake = Fake()
    code = verify_record.main(["--head", HEAD, "--worktree", WT, "--branch", "br"], run_command=fake, has_gh=False)
    assert code == 0 and "NOT CHECKED: gh not found" in capsys.readouterr().out
    assert not any(call[0] == "gh" for call in fake.calls)


def test_a_gh_call_that_runs_and_fails_exits_1(capsys):
    fake = Fake({"gh pr list --head br --state all --json number,state,headRefOid,baseRefName": fail(1, "api down")})
    code = verify_record.main(["--head", HEAD, "--worktree", WT, "--branch", "br"], run_command=fake, has_gh=True)
    assert code == 1 and "NOT CHECKED: 'gh pr list --head br" in capsys.readouterr().out


def test_gh_lists_the_prs_on_and_stacked_on_the_branch():
    fake = Fake({
        "gh pr list --head br --state all --json number,state,headRefOid,baseRefName":
            ok('[{"number": 7, "state": "OPEN", "headRefOid": "x", "baseRefName": "main"}]'),
        "gh pr list --base br --state all --json number,state,headRefName,headRefOid":
            ok('[{"number": 9, "state": "OPEN", "headRefName": "child", "headRefOid": "y"}]'),
    })
    lines = verify_record.remote_lines(fake, opts(branch="br"))
    assert "#7 OPEN headRefOid=x baseRefName=main" in lines[1].text
    assert "gh pr list --base br: #9 OPEN headRefName=child headRefOid=y" in lines[2].text


def test_a_failing_command_exits_1_with_its_reason_on_its_line(capsys):
    fake = Fake({f"git -C {WT} status --porcelain": fail(128, "fatal: not a git repository")})
    code = verify_record.main(["--head", HEAD, "--worktree", WT], run_command=fake, has_gh=False)
    out = capsys.readouterr().out
    assert code == 1 and "NOT CHECKED:" in out and "not a git repository" in out and "status --porcelain" in out


def test_kept_versions_in_both_naming_forms_sorted_by_number(tmp_path):
    for name in ("ac6_run.sh", "ac6_run.v4.sh", "ac6_run.v10.sh", "ac6_run.v2.sh", "mutants.py", "mutants.py.v1", "other.v3.sh"):
        (tmp_path / name).write_text(name, encoding="utf-8")
    assert [p.name for p in verify_record.kept_versions(tmp_path / "ac6_run.sh")] == ["ac6_run.v2.sh", "ac6_run.v4.sh", "ac6_run.v10.sh"]
    assert [p.name for p in verify_record.kept_versions(tmp_path / "mutants.py")] == ["mutants.py.v1"]
    assert verify_record.kept_versions(tmp_path / "other.v3.sh") == []


def test_the_script_hash_is_the_sha256_of_its_bytes_and_a_missing_script_is_not_checked(tmp_path):
    script = tmp_path / "kit.sh"
    HI, OLD = b"echo hi\n", b"echo old\n"
    script.write_bytes(HI)
    (tmp_path / "kit.v1.sh").write_bytes(OLD)
    lines = verify_record.script_lines(verify_record.Options(head=HEAD, scripts=(str(script), str(tmp_path / "nope.sh"))))
    assert f"sha256 {hashlib.sha256(HI).hexdigest()}" in lines[0].text
    assert f"kit.v1.sh {hashlib.sha256(OLD).hexdigest()}" in lines[1].text
    assert lines[2].text.startswith("NOT CHECKED: cannot read") and not lines[2].ok


def test_every_line_is_labelled_executed_and_only_the_allowed_commands_run():
    fake = Fake()
    lines = verify_record.build_block(opts(branch="br"), fake)
    assert all("(executed:" in line.text for line in lines[1:])
    allowed = {"rev-parse", "rev-list", "status", "merge-base", "merge-tree", "diff", "ls-remote"}
    for call in fake.calls:
        if call[0] == "git":
            rest = call[3:]
            sub = rest[2] if rest[:1] == ["-c"] else rest[0]
            assert sub in allowed, call
        else:
            assert call[:3] == ["gh", "pr", "list"], call


def test_the_reused_pr_status_names_still_exist():
    from tools.delivery.pr_status import CommandResult, CommandRunner, default_run_command, _git, _gh_json  # noqa: F401,F811

    assert verify_record._git is _git and verify_record._gh_json is _gh_json and verify_record.default_run_command is default_run_command


# --------------------------------------------------------------------------- one real git repo


def _run(root, *args):
    done = subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          check=True, capture_output=True, text=True)
    return done.stdout.strip()


def _commit(root, files, message):
    for name, text in files.items():
        path = Path(root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _run(root, "add", "-A")
    _run(root, "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    _run(root, "init", "-q", "-b", "main")
    _commit(root, {"docs/REGISTRY.yaml": "entries: 1\n", "keep.txt": "keep\n"}, "base")
    _run(root, "switch", "-q", "-c", "feature")
    return root


def _args(root):
    return ["--head", _run(root, "rev-parse", "HEAD"), "--worktree", str(root), "--base-ref", "main"]


def test_a_real_merge_tree_conflict_lists_the_registry_path(repo, capsys):
    _commit(repo, {"docs/REGISTRY.yaml": "entries: feature\n"}, "feature edit")
    _run(repo, "switch", "-q", "main")
    _commit(repo, {"docs/REGISTRY.yaml": "entries: main\n"}, "main edit")
    _run(repo, "switch", "-q", "feature")
    assert verify_record.main(_args(repo), has_gh=False) == 0
    out = capsys.readouterr().out
    assert "merge-tree CONFLICTS in 1 path(s): docs/REGISTRY.yaml" in out and "NOT an ancestor" in out


def test_a_real_clean_branch_equals_its_head_tree_and_the_run_changes_nothing(repo, capsys):
    _commit(repo, {"new.txt": "new\n"}, "feature")
    (repo / "dirty.txt").write_text("untracked\n", encoding="utf-8")
    (repo / "keep.txt").write_text("changed\n", encoding="utf-8")

    def state():
        tracked = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(repo.rglob("*"))
                   if p.is_file() and ".git" not in p.parts}
        return _run(repo, "status", "--porcelain"), _run(repo, "for-each-ref"), tracked

    before = state()
    assert verify_record.main(_args(repo), has_gh=False) == 0
    out = capsys.readouterr().out
    assert state() == before
    assert "equals the head tree" in out and "1 tracked-modified, 1 untracked" in out
    assert "is an ancestor of the head" in out and "src/ diff vs main: 0 file(s), +0/-0" in out


@pytest.mark.parametrize("main_text, clean", [
    ("main\nb\nc\nd\ne\n", True),  # main changed the first line, the branch the last
    ("a\nb\nc\nd\nmain\n", False),  # both changed the last line
])
def test_a_real_registry_with_the_regen_attribute_merges_as_text(repo, capsys, main_text, clean):
    _run(repo, "switch", "-q", "main")
    _commit(repo, {".gitattributes": "docs/REGISTRY.yaml merge=registry-regen\n",
                   "docs/REGISTRY.yaml": "a\nb\nc\nd\ne\n"}, "attribute")
    _run(repo, "switch", "-q", "-C", "feature")
    _commit(repo, {"docs/REGISTRY.yaml": "a\nb\nc\nd\nfeature\n"}, "feature edit")
    _run(repo, "switch", "-q", "main")
    _commit(repo, {"docs/REGISTRY.yaml": main_text}, "main edit")
    _run(repo, "switch", "-q", "feature")
    assert verify_record.main(_args(repo), has_gh=False) == 0
    out = capsys.readouterr().out
    expected = "merge-tree clean, result tree" if clean else "merge-tree CONFLICTS in 1 path(s): docs/REGISTRY.yaml"
    assert expected in out
