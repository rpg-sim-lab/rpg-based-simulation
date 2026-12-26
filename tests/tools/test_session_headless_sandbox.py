"""The bubblewrap confinement of a headless worker: the mount list, and real confined writes in a scratch repository
(TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER). The real-bubblewrap tests are skipped where it cannot run."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402
from tools.sessions import headless_runs as hr  # noqa: E402
from tools.sessions import headless_sandbox as sb  # noqa: E402
from tools.sessions import state as st  # noqa: E402

_GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@t"}


def _usable() -> bool:
    try:
        sb.check_sandbox()
    except hr.RunRefused:
        return False
    return True


needs_bwrap = pytest.mark.skipif(not _usable(), reason="bubblewrap is not installed or cannot start here")


def _git(tree: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(tree), *args], check=True, capture_output=True, text=True,
                          env={**os.environ, **_GIT_ENV}).stdout.strip()


class Scratch:
    def __init__(self, tmp: Path):
        self.main = (tmp / "main").resolve()
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.main)], check=True)
        (self.main / "a.txt").write_text("a\n", encoding="utf-8")
        _git(self.main, "add", "-A")
        _git(self.main, "commit", "-q", "-m", "init")
        self.wt, self.other = tmp / "wt", tmp / "other"
        _git(self.main, "worktree", "add", "-q", "-b", "topic", str(self.wt))
        _git(self.main, "worktree", "add", "-q", "-b", "other", str(self.other))
        self.common = self.main / ".git"
        self.run = st.state_root(self.wt) / "_runs" / "T" / "r1"
        (self.run / "tmp").mkdir(parents=True)
        self.home = tmp / "home"
        (self.home / ".claude").mkdir(parents=True)
        (self.home / "note").write_text("home\n", encoding="utf-8")

    def argv(self, host: sb.HostPaths = sb.HostPaths(), worktree: Path | None = None) -> list[str]:
        return sb.sandbox_argv(worktree or self.wt, self.run, self.common, host, self.home)

    def sh(self, script: str, host: sb.HostPaths = sb.HostPaths(),
           worktree: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([*self.argv(host, worktree), "sh", "-c", script], cwd=worktree or self.wt,
                              capture_output=True, text=True, timeout=60, env={**os.environ, **_GIT_ENV})


@pytest.fixture
def scratch(tmp_path):
    return Scratch(tmp_path)


@pytest.fixture
def visible(scratch, tmp_path, monkeypatch):
    """The scratch tree lies under /tmp: mount the worker's /tmp elsewhere so the rest of it stays visible."""
    mount = tmp_path / "scratch-tmp"
    mount.mkdir()
    monkeypatch.setattr(sb, "TMP_MOUNT", str(mount))
    return scratch


def _binds(argv: list[str], flag: str) -> list[str]:
    return [argv[i + 2] for i, a in enumerate(argv) if a == flag]


def test_the_mounts_come_in_order_and_a_later_one_wins(visible):
    (visible.home / ".claude.json").write_text("{}", encoding="utf-8")
    (visible.run / "claude.json").write_text("{}", encoding="utf-8")
    argv = visible.argv(sb.HostPaths(("~/.claude",), ("~/note",)))
    assert argv[:4] == ["bwrap", "--ro-bind", "/", "/"] and argv[-1] == "--"
    assert not any(a.startswith("--unshare") for a in argv) and "--die-with-parent" in argv
    bound = _binds(argv, "--bind")
    assert bound.index(str(visible.wt)) < bound.index(str(visible.home / ".claude")) < bound.index(sb.TMP_MOUNT)
    assert bound[-1] == str(visible.home / ".claude.json")
    assert str(visible.common / "worktrees" / "wt") in bound and str(visible.common) not in bound
    assert _binds(argv, "--ro-bind")[1:] == [str(visible.home / "note"), str(visible.wt / ".git")]
    last_bind = max(i for i, a in enumerate(argv) if a == "--bind")
    assert argv.index(str(visible.home / "note")) > last_bind


def test_a_missing_path_is_skipped_and_a_glob_expands(scratch):
    for name in ("p1", "p2"):
        (scratch.home / ".claude" / name).mkdir()
    argv = scratch.argv(sb.HostPaths(("~/.claude/p*", "~/nothing"), ("~/also-nothing", "~/no/*.sh")))
    assert {str(scratch.home / ".claude" / n) for n in ("p1", "p2")} <= set(_binds(argv, "--bind"))
    assert not any("nothing" in a or a.endswith("*.sh") for a in argv)
    assert str(scratch.common / AGENT_MONITORING.name) not in argv


@pytest.mark.parametrize("pattern", ["~/gone", "~/no/*.d", "~/no/rpg.lock"])
def test_a_missing_shared_path_refuses_the_start_by_name(scratch, pattern):
    with pytest.raises(hr.RunRefused, match=pattern.replace("*", r"\*")):
        sb.require_host_paths(sb.HostPaths(("~/.claude", pattern)), scratch.home)


def test_a_missing_lock_file_is_created_empty_and_a_missing_read_only_path_is_allowed(scratch):
    sb.require_host_paths(sb.HostPaths(("~/rpg.lock",), ("~/nothing",)), scratch.home)
    assert (scratch.home / "rpg.lock").read_bytes() == b""


def test_paths_under_tmp_are_bound_again_after_the_tmp_mount(scratch):
    bound = _binds(scratch.argv(), "--bind")
    tmp = bound.index(str(Path(sb.TMP_MOUNT).resolve()))
    assert str(scratch.wt) in bound[tmp + 1:] and str(scratch.run) in bound[tmp + 1:]


def test_a_symlinked_worktree_is_mounted_at_its_real_folder(scratch, tmp_path):
    link = tmp_path / "link"
    link.symlink_to(scratch.wt)
    argv = scratch.argv(worktree=link)
    assert str(scratch.wt) in argv and str(link) not in argv


def test_a_missing_bubblewrap_is_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(hr.RunRefused, match="needs bubblewrap"):
        sb.check_sandbox()


@needs_bwrap
def test_a_write_in_the_worktree_works(visible):
    assert visible.sh("echo x > new.txt").returncode == 0 and (visible.wt / "new.txt").read_text() == "x\n"


@needs_bwrap
def test_a_git_commit_in_the_worktree_works(visible):
    out = visible.sh("echo x > new.txt && git add new.txt && git commit -q -m inside")
    assert out.returncode == 0, out.stderr
    assert _git(visible.wt, "log", "-1", "--format=%s") == "inside"


@needs_bwrap
def test_a_write_in_the_run_folder_works(visible):
    assert visible.sh(f"echo x > '{visible.run}/report.json'").returncode == 0
    assert (visible.run / "report.json").is_file()


@needs_bwrap
def test_a_write_in_tmp_lands_in_the_run_folder(scratch):
    out = scratch.sh("echo x > /tmp/scratch-file")
    assert out.returncode == 0, out.stderr
    assert (scratch.run / "tmp" / "scratch-file").read_text() == "x\n"


@needs_bwrap
@pytest.mark.parametrize("target", ["other", "home", "config", "hooks", "dot-git", "main-checkout"])
def test_a_write_outside_the_workers_own_folders_fails(visible, target):
    path = {"other": visible.other / "a.txt", "home": visible.home / "note", "config": visible.common / "config",
            "hooks": visible.common / "hooks" / "pre-commit", "dot-git": visible.wt / ".git",
            "main-checkout": visible.main / "a.txt"}[target]
    before = path.read_bytes() if path.exists() else None
    out = visible.sh(f"echo x >> '{path}'")
    assert out.returncode != 0 and "Read-only file system" in out.stderr
    assert (path.read_bytes() if path.exists() else None) == before


@needs_bwrap
def test_a_host_read_only_path_wins_over_a_writable_one(visible):
    (visible.home / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
    host = sb.HostPaths(("~/.claude",), ("~/.claude/settings.json",))
    assert visible.sh(f"echo x > '{visible.home}/.claude/other'", host).returncode == 0
    assert visible.sh(f"echo x > '{visible.home}/.claude/settings.json'", host).returncode != 0


@needs_bwrap
def test_the_claude_json_write_goes_to_the_copy(visible):
    (visible.home / ".claude.json").write_text("real", encoding="utf-8")
    (visible.run / "claude.json").write_text("copy", encoding="utf-8")
    assert visible.sh(f"echo x > '{visible.home}/.claude.json'").returncode == 0
    assert (visible.home / ".claude.json").read_text() == "real" and (visible.run / "claude.json").read_text() == "x\n"


@needs_bwrap
def test_a_symlinked_worktree_is_writable_through_the_link(visible, tmp_path):
    link = tmp_path / "link"
    link.symlink_to(visible.wt)
    assert visible.sh("echo x > via-link.txt", worktree=link).returncode == 0
    assert (visible.wt / "via-link.txt").is_file()
