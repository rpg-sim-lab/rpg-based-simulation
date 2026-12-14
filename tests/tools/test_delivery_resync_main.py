"""Tests for tools/delivery/resync_main.sh (TCK-20261213-REGISTRY-RESYNC-SCRIPT-MERGES-MAIN-AND-REGENERATES).

Each test has a bare origin and a clone in tmp_path, with a stub `tools/generate_registry.py` whose registry is the
sorted list of the files under docs/. The real script and the real merge_ready.py run against them. No network.
"""
import os
import subprocess
from pathlib import Path

import pytest

from tools.agent_working_paths import AGENT_MONITORING

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "delivery" / "resync_main.sh"
SHARD = (AGENT_MONITORING / "data" / "2026-W51" / "x.tools.jsonl").as_posix()
_STUB = '''import sys
from pathlib import Path
if Path("docs/fail-generator.md").exists():
    sys.exit(1)
if Path("docs/spoil-merged-file.md").exists():
    Path("other.txt").write_text("spoiled\\n")
    sys.exit(1)
want = "".join(f"{p.name}\\n" for p in sorted(Path("docs").glob("*.md")))
target = Path("docs/REGISTRY.yaml")
if "--check" in sys.argv:
    sys.exit(0 if target.read_text() == want and not Path("docs/fail-check.md").exists() else 2)
target.write_text(want)
'''
_ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, env=_ENV, check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, files, message):
    for path, text in files.items():
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        git(repo, "add", path)
    git(repo, "commit", "-q", "-m", message)


def resync(repo, *args):
    return subprocess.run(["bash", str(SCRIPT), *args], cwd=repo, env=_ENV, capture_output=True, text=True, timeout=60)


@pytest.fixture
def repo(tmp_path):
    """A clone on branch `work`, level with origin/main."""
    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    git(clone, "switch", "-q", "-c", "main")
    commit(clone, {"tools/generate_registry.py": _STUB, ".gitattributes": "docs/REGISTRY.yaml merge=registry-regen\n",
                   "docs/a.md": "a\n", "docs/REGISTRY.yaml": "a.md\n", "shared.txt": "1\n2\n3\n4\n5\n6\n7\n8\n9\n",
                   SHARD: "{}\n"}, "init")
    git(clone, "push", "-q", "origin", "main")
    git(clone, "switch", "-q", "-c", "work")
    return clone


def advance_main(repo, files):
    """Commit on origin's main, leaving the clone on `work` with a stale origin/main."""
    git(repo, "switch", "-q", "main")
    before = git(repo, "rev-parse", "origin/main")
    commit(repo, files, "main moves")
    git(repo, "push", "-q", "origin", "main")
    git(repo, "update-ref", "refs/remotes/origin/main", before)
    git(repo, "switch", "-q", "work")


def head(repo):
    return git(repo, "rev-parse", "HEAD")


def assert_stopped_clean(repo, done, old_head):
    assert done.returncode == 1, done.stdout + done.stderr
    assert head(repo) == old_head
    assert git(repo, "status", "--porcelain") == ""
    assert not (repo / ".git" / "MERGE_HEAD").exists()


def test_clean_merge_gives_one_two_parent_commit_and_the_same_own_diff(repo):
    commit(repo, {"own.txt": "own\n"}, "own work")
    old = head(repo)
    advance_main(repo, {"other.txt": "main\n"})
    done = resync(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    assert git(repo, "rev-list", "--parents", "-n", "1", "HEAD").split()[1:] == [old, git(repo, "rev-parse", "origin/main")]
    assert " UNCHANGED" in done.stdout
    assert "push with: git push origin HEAD:refs/heads/work" in done.stdout
    assert git(repo, "status", "--porcelain") == ""


def test_a_registry_only_conflict_is_regenerated_in_the_merge_commit(repo):
    git(repo, "config", "merge.registry-regen.driver", "true")  # an installed driver must not hide the conflict
    commit(repo, {"docs/own.md": "own\n", "docs/REGISTRY.yaml": "a.md\nown.md\n"}, "own doc")
    old = head(repo)
    advance_main(repo, {"docs/main.md": "main\n", "docs/REGISTRY.yaml": "a.md\nmain.md\n"})
    done = resync(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "CONFLICT" in done.stdout
    assert (repo / "docs" / "REGISTRY.yaml").read_text() == "a.md\nmain.md\nown.md\n"
    assert git(repo, "rev-list", "--count", f"{old}..HEAD", "--first-parent") == "1"
    assert len(git(repo, "rev-list", "--parents", "-n", "1", "HEAD").split()) == 3
    assert " UNCHANGED" in done.stdout
    assert git(repo, "status", "--porcelain") == ""


def test_any_other_conflict_aborts(repo):
    commit(repo, {"shared.txt": "own\n"}, "own edit")
    old = head(repo)
    advance_main(repo, {"shared.txt": "main\n"})
    done = resync(repo)
    assert_stopped_clean(repo, done, old)
    assert "conflicts other than docs/REGISTRY.yaml: shared.txt" in done.stderr


@pytest.mark.parametrize("registry_on_main", ["a.md\n", "a.md\nfail-generator.md\n"])
def test_a_failing_generator_aborts(repo, registry_on_main):
    """The second case also changes the registry on main, so the abort has a regenerated path to restore."""
    commit(repo, {"own.txt": "own\n"}, "own work")
    old = head(repo)
    advance_main(repo, {"docs/fail-generator.md": "x\n", "docs/REGISTRY.yaml": registry_on_main})
    done = resync(repo)
    assert_stopped_clean(repo, done, old)
    assert "generate_registry.py failed" in done.stderr


def test_a_changed_own_diff_exits_3_and_is_not_pushed(repo):
    commit(repo, {"shared.txt": "1\n2\n3\n4\n5\n6\n7\n8\nown\n"}, "own edit of the last line")
    advance_main(repo, {"shared.txt": "main\n2\n3\n4\n5\n6\n7\n8\n9\n"})
    done = resync(repo, "--push")
    assert done.returncode == 3, done.stdout + done.stderr
    assert " CHANGED" in done.stdout and "WARN" in done.stderr
    assert len(git(repo, "rev-list", "--parents", "-n", "1", "HEAD").split()) == 3  # the merge is kept
    assert git(repo, "ls-remote", "origin", "refs/heads/work") == ""


def test_push_reaches_the_origin(repo):
    commit(repo, {"own.txt": "own\n"}, "own work")
    advance_main(repo, {"other.txt": "main\n"})
    done = resync(repo, "--push")
    assert done.returncode == 0, done.stdout + done.stderr
    assert git(repo, "ls-remote", "origin", "refs/heads/work").split()[0] == head(repo)


def test_a_branch_with_no_own_change_merges(repo):
    advance_main(repo, {"other.txt": "main\n"})
    done = resync(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "own diff: empty -> empty UNCHANGED" in done.stdout


def test_up_to_date_commits_nothing(repo):
    old = head(repo)
    done = resync(repo)
    assert done.returncode == 0 and "up to date" in done.stdout
    assert head(repo) == old


@pytest.mark.parametrize("prepare, reason", [
    (lambda repo: git(repo, "switch", "-q", "main"), "on main"),
    (lambda repo: git(repo, "switch", "-q", "--detach"), "detached HEAD"),
    (lambda repo: (repo / "new.txt").write_text("x\n"), "the tree is not clean"),
    (lambda repo: (repo / SHARD).write_text("{}\n{}\n"), "Only monitoring shards are dirty"),
])
def test_refusals(repo, prepare, reason):
    advance_main(repo, {"other.txt": "main\n"})
    prepare(repo)
    old = head(repo)
    done = resync(repo)
    assert done.returncode == 1, done.stdout + done.stderr
    assert reason in done.stderr
    assert head(repo) == old


def test_an_unknown_argument_is_usage(repo):
    done = resync(repo, "--force")
    assert done.returncode == 2 and "usage:" in done.stderr


def test_a_failing_check_aborts(repo):
    commit(repo, {"own.txt": "own\n"}, "own work")
    old = head(repo)
    advance_main(repo, {"docs/fail-check.md": "x\n"})
    done = resync(repo)
    assert_stopped_clean(repo, done, old)
    assert "generate_registry.py --check failed" in done.stderr


def test_a_failed_abort_stops_and_says_the_tree_is_mid_merge(repo):
    """The generator edits a file the merge brought in and fails, so `git merge --abort` refuses."""
    commit(repo, {"own.txt": "own\n"}, "own work")
    advance_main(repo, {"docs/spoil-merged-file.md": "x\n", "other.txt": "main\n"})
    done = resync(repo)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "STOPPED: generate_registry.py failed; merge --abort failed, the tree is mid-merge" in done.stderr
    assert (repo / ".git" / "MERGE_HEAD").exists()


def test_a_merge_in_progress_is_refused_and_left_alone(repo):
    commit(repo, {"own.txt": "own\n"}, "own work")
    advance_main(repo, {"other.txt": "main\n"})
    git(repo, "fetch", "-q", "origin", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "origin/main")
    done = resync(repo)
    assert done.returncode == 1 and "a merge is already in progress" in done.stderr
    assert (repo / ".git" / "MERGE_HEAD").exists()


def test_it_runs_from_a_subfolder(repo):
    commit(repo, {"own.txt": "own\n"}, "own work")
    advance_main(repo, {"other.txt": "main\n"})
    done = resync(repo / "docs")
    assert done.returncode == 0, done.stdout + done.stderr
    assert " UNCHANGED" in done.stdout
    assert git(repo, "status", "--porcelain") == ""
