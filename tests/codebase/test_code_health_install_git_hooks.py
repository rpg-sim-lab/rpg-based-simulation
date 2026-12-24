"""Tests for the opt-in git hook installer and the pre-commit config (TCK-20261003-PREK-GIT-HOOKS-OPT-IN,
TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6).

Every test uses a temporary git repository (never this machine's shared .git/hooks) and the real prek binary.
The temporary repository gets a copy of the real hook scripts, config, `codebase/health` and installer, so the
real commit-time path is what runs.

prek 0.6 installs the hook in one of two forms: a shim in the hooks directory (Git < 2.54, or a prek shim already
there) or a registration in git config (Git >= 2.54). The `form` parameter forces either one on any git by putting
a `git` wrapper first on PATH for the install and uninstall only; the wrapper changes nothing but the version prek
reads from `git --version`. Commits always run with the real git. A commit through the config form needs a git
that runs config-registered hooks (2.54+): those tests skip on an older git, and
`test_the_registered_config_command_run_through_a_shell_skips_or_reaches_prek` runs the registered command through
`sh -c` the way git does, on any git. CI (git 2.56) runs the config form end to end.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
import yaml

from codebase.health import registry
from codebase.health.registry import Row
from codebase.hooks import install_git_hooks as installer

_REPO = Path(__file__).resolve().parent.parent.parent
_BARE = "def f():\n    try:\n        pass\n    except:\n        pass\n"
_PREK = Path(sys.executable).parent / "prek"
_REAL_GIT = shutil.which("git")
_FORCED_VERSION = {"shim": "2.53.0", "config": "2.56.0"}
_SKIP_LINE = "pre-commit hook skipped: prek not found (project environment not synced: uv sync)"


def _git_version() -> tuple[int, int]:
    found = re.match(r"git version (\d+)\.(\d+)", subprocess.run(["git", "--version"], capture_output=True, text=True).stdout)
    assert found, "git --version"
    return int(found.group(1)), int(found.group(2))


_CONFIG_HOOKS_RUN = _git_version() >= (2, 54)


def _git(cwd: Path, *args: str, env=None, check=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check, env=env)


def _env() -> dict:
    # The hook scripts call `python3` and the launcher calls `prek`: the project environment must be first on PATH.
    return {**os.environ, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}


def _forced_env(root: Path, form: str | None) -> dict:
    """`_env()`, plus a `git` wrapper that reports the version selecting `form` to prek (None: the real git)."""
    env = _env()
    if form is None:
        return env
    wrapper = root.parent / "forced-git" / "git"
    wrapper.parent.mkdir(exist_ok=True)
    wrapper.write_text(textwrap.dedent(f"""\
        #!/bin/sh
        for a in "$@"; do [ "$a" = "--version" ] && {{ echo "git version $FORCED_GIT_VERSION"; exit 0; }}; done
        exec {_REAL_GIT} "$@"
        """))
    wrapper.chmod(0o755)
    return {**env, "PATH": f"{wrapper.parent}{os.pathsep}{env['PATH']}", "FORCED_GIT_VERSION": _FORCED_VERSION[form]}


def _commits_run(form: str) -> None:
    if form == "config" and not _CONFIG_HOOKS_RUN:
        pytest.skip("this git runs no hooks registered in git config (needs 2.54+); the registered command is run "
                    "through sh by test_the_registered_config_command_run_through_a_shell_skips_or_reaches_prek, "
                    "and CI (git 2.56) runs this form end to end")


def _row(file, rule, ceiling):
    return Row(file, None, "ruff", rule, ceiling, ceiling, "2026-10-03", False, None)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    shutil.copytree(_REPO / "codebase", root / "codebase", ignore=shutil.ignore_patterns("__pycache__", "baselines"))
    (root / "tools" / "hooks").mkdir(parents=True)
    shutil.copy(_REPO / "tools" / "hooks" / "post-commit-reindex.sh", root / "tools" / "hooks" / "post-commit-reindex.sh")
    shutil.copy(_REPO / ".pre-commit-config.yaml", root / ".pre-commit-config.yaml")
    (root / "pyproject.toml").write_text('[tool.ruff.lint]\nselect = ["E722"]\n')
    (root / "codebase" / "baselines").mkdir(parents=True)
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text(_BARE)
    (root / "src" / "b.py").write_text("x = 1\n")
    registry.write_rows(root / "codebase" / "baselines" / "code_health_exceptions.jsonl", [_row("src/a.py", "E722", 1)])
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "baseline", "--no-verify")
    return root


@pytest.fixture(params=["shim", "config"])
def form(request):
    return request.param


def _install(root: Path, action: str = "install", form: str | None = None, prek: Path | None = None):
    command = [sys.executable, str(_REPO / "codebase" / "hooks" / "install_git_hooks.py"), action, "--repo", str(root)]
    return subprocess.run(command + (["--prek", str(prek)] if prek else []), capture_output=True, text=True, env=_forced_env(root, form))


def _hooks(root: Path) -> Path:
    return root / ".git" / "hooks"


def _hook(root: Path, name: str) -> Path:
    return _hooks(root) / name


def _registered(root: Path) -> tuple[str | None, bool]:
    return installer.installed_form(root, _hooks(root))


def _config_lines(root: Path) -> list[str]:
    return [l for l in _git(root, "config", "--local", "--list").stdout.splitlines() if "prek" in l.lower()]


def _snapshot(root: Path) -> dict:
    files = {p.name: p.read_bytes() for p in _hooks(root).iterdir() if not p.name.endswith(".sample")}
    return {**files, "git config": _config_lines(root)}


def _commit(root: Path, message: str, env=None):
    return _git(root, "commit", "-q", "-m", message, env=env or _env(), check=False)


def test_install_creates_both_hooks_and_warns_that_the_hooks_directory_is_shared(repo, form):
    done = _install(repo, form=form)
    assert done.returncode == 0, done.stderr
    assert "shared by every worktree on this machine" in done.stdout
    assert "post-commit: installed" in done.stdout and f"pre-commit: prek hook installed ({form};" in done.stdout
    assert _registered(repo) == (form, True), "the hook launches through the guard launcher"
    assert installer.LAUNCHER_MARKER in _hook(repo, "prek-guard").read_text() and os.access(_hook(repo, "prek-guard"), os.X_OK)
    assert os.access(_hook(repo, "post-commit"), os.X_OK)
    assert _hook(repo, "post-commit").read_bytes() == (repo / "tools" / "hooks" / "post-commit-reindex.sh").read_bytes()
    assert _hook(repo, "pre-commit").exists() == (form == "shim"), "the config form writes no shim"


def test_a_second_install_changes_nothing(repo, form):
    _install(repo, form=form)
    before = _snapshot(repo)
    done = _install(repo, form=form)
    assert before == _snapshot(repo) and done.returncode == 0
    assert "post-commit: already installed, unchanged" in done.stdout
    assert f"pre-commit: prek hook already installed ({form}), unchanged" in done.stdout


def test_a_different_existing_post_commit_is_kept_not_overwritten(repo):
    _hook(repo, "post-commit").write_text("#!/bin/sh\necho mine\n")
    done = _install(repo)
    assert _hook(repo, "post-commit").read_text() == "#!/bin/sh\necho mine\n"
    assert "post-commit: a different hook already exists and was kept (not overwritten)" in done.stdout


def test_a_foreign_pre_commit_hook_is_kept_and_still_runs(repo, form):
    _commits_run(form)
    _hook(repo, "pre-commit").write_text("#!/bin/sh\necho foreign-pre-commit-ran\nexit 0\n")
    _hook(repo, "pre-commit").chmod(0o755)
    done = _install(repo, form=form)
    assert done.returncode == 0, done.stderr
    if form == "shim":
        assert "kept as pre-commit.legacy and still runs" in done.stdout and _hook(repo, "pre-commit.legacy").exists()
    else:
        assert "kept in place" in done.stdout and "foreign-pre-commit-ran" in _hook(repo, "pre-commit").read_text()
    (repo / "src" / "b.py").write_text("x = 2\n")
    _git(repo, "add", "src/b.py")
    committed = _commit(repo, "change")
    assert committed.returncode == 0, committed.stderr + committed.stdout
    assert "foreign-pre-commit-ran" in committed.stdout + committed.stderr


def test_post_merge_and_other_hooks_are_never_touched(repo, form):
    _hook(repo, "post-merge").write_text("#!/bin/sh\necho merge\n")
    _hook(repo, "pre-push").write_text("#!/bin/sh\necho push\n")
    _install(repo, form=form)
    assert _hook(repo, "post-merge").read_text() == "#!/bin/sh\necho merge\n"
    assert _hook(repo, "pre-push").read_text() == "#!/bin/sh\necho push\n"
    _install(repo, "uninstall", form=form)
    assert _hook(repo, "post-merge").read_text() == "#!/bin/sh\necho merge\n" and _hook(repo, "pre-push").exists()


def test_uninstall_removes_only_what_was_installed_and_restores_the_legacy_hook(repo, form):
    _hook(repo, "pre-commit").write_text("#!/bin/sh\necho legacy\n")
    _hook(repo, "pre-commit").chmod(0o755)
    _install(repo, form=form)
    done = _install(repo, "uninstall", form=form)
    assert done.returncode == 0, done.stderr
    assert _hook(repo, "pre-commit").read_text() == "#!/bin/sh\necho legacy\n"
    assert not _hook(repo, "post-commit").exists() and not _hook(repo, "prek-guard").exists()
    assert not _hook(repo, "pre-commit.legacy").exists()
    assert _config_lines(repo) == [] and _registered(repo) == (None, False)


def test_uninstall_leaves_a_post_commit_hook_that_is_not_ours(repo):
    _hook(repo, "post-commit").write_text("#!/bin/sh\necho mine\n")
    _install(repo)
    done = _install(repo, "uninstall")
    assert _hook(repo, "post-commit").read_text() == "#!/bin/sh\necho mine\n"
    assert "post-commit: not ours or not installed, left alone" in done.stdout


def test_the_hooks_directory_is_the_common_one_for_a_worktree(repo, tmp_path, form):
    """prek 0.6 defaults to --scope worktree in a linked worktree; the installer passes --scope repo."""
    _git(repo, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "side")
    done = _install(tmp_path / "wt", form=form)
    assert done.returncode == 0, done.stderr
    assert _registered(repo) == (form, True), "installed once, into the shared directory or the common config"
    assert _hook(repo, "prek-guard").exists()


def test_a_real_commit_with_a_new_violation_is_rejected_with_the_ratchet_message(repo, form):
    _commits_run(form)
    _install(repo, form=form)
    (repo / "src" / "b.py").write_text(_BARE)
    _git(repo, "add", "src/b.py")
    done = _commit(repo, "new violation")
    assert done.returncode != 0
    text = done.stdout + done.stderr
    assert "NEW violations (no baseline row)" in text and "src/b.py" in text
    assert _git(repo, "log", "--oneline").stdout.count("\n") == 1, "the commit was not created"


def test_a_real_commit_touching_only_grandfathered_code_passes(repo, form):
    _commits_run(form)
    _install(repo, form=form)
    (repo / "src" / "a.py").write_text(_BARE + "\nVALUE = 1\n")
    _git(repo, "add", "src/a.py")
    done = _commit(repo, "grandfathered only")
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_hook_checks_the_staged_content_not_the_working_tree(repo, form):
    """prek stashes unstaged changes: a violation only in the unstaged part must not block the commit."""
    _commits_run(form)
    _install(repo, form=form)
    (repo / "src" / "b.py").write_text("x = 1\ny = 2\n")
    _git(repo, "add", "src/b.py")
    (repo / "src" / "b.py").write_text("x = 1\ny = 2\n" + _BARE)  # the new violation is unstaged only
    done = _commit(repo, "staged part is clean")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "except:" in (repo / "src" / "b.py").read_text(), "the unstaged change is restored after the hook"


def test_a_worktree_without_the_project_environment_is_not_blocked(repo, form):
    _commits_run(form)
    _install(repo, form=form)
    (repo / "src" / "b.py").write_text(_BARE)
    _git(repo, "add", "src/b.py")
    _git(repo, "rm", "-rq", "codebase/health")  # staged deletion: prek restores unstaged changes before the hook runs
    done = _commit(repo, "no environment")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "code-health hook skipped: environment not synced" in done.stdout + done.stderr


# ── the shared hook must never block a worktree that cannot run it ─────────────────


def _bare_env() -> dict:
    """A PATH with no prek and no project environment: what a worktree on a plain machine has."""
    env = {**os.environ, "PATH": "/usr/bin:/bin"}
    assert shutil.which("prek", path=env["PATH"]) is None
    return env


def test_a_commit_in_a_checkout_without_the_config_file_is_not_blocked(repo, form):
    """A branch cut before .pre-commit-config.yaml existed has no config; prek's hook would fail every commit there."""
    _commits_run(form)
    _install(repo, form=form)
    _git(repo, "rm", "-q", ".pre-commit-config.yaml")
    (repo / "src" / "b.py").write_text(_BARE)  # would be rejected if the hooks ran, but there is no config
    _git(repo, "add", "src/b.py")
    done = _commit(repo, "no config in this tree")
    assert done.returncode == 0, done.stdout + done.stderr


def test_control_a_plain_prek_install_without_the_flag_does_block_a_commit_without_the_config(repo):
    """Proves the test above discriminates: prek's own default install fails here (exit 1)."""
    done = subprocess.run([str(_PREK), "install", "--hook-type", "pre-commit"], cwd=repo, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    _git(repo, "rm", "-q", ".pre-commit-config.yaml")
    (repo / "src" / "b.py").write_text("x = 2\n")
    _git(repo, "add", "src/b.py")
    blocked = _commit(repo, "x")
    assert blocked.returncode != 0 and "No prek configuration found" in blocked.stdout + blocked.stderr


def _removable_prek(tmp_path: Path) -> Path:
    copy = tmp_path / "bin" / "prek"
    copy.parent.mkdir(exist_ok=True)
    shutil.copy(_PREK, copy)
    return copy


def test_a_commit_where_prek_cannot_be_resolved_skips_with_a_visible_line_instead_of_failing(repo, tmp_path, form):
    _commits_run(form)
    copy = _removable_prek(tmp_path)
    assert _install(repo, form=form, prek=copy).returncode == 0
    assert str(copy) in _hook(repo, "prek-guard").read_text(), "the launcher hard-codes the prek it was installed with"
    copy.unlink()  # the environment was re-synced without prek, or deleted
    (repo / "src" / "b.py").write_text("x = 2\n")
    _git(repo, "add", "src/b.py")
    done = _commit(repo, "prek is gone", env=_bare_env())
    assert done.returncode == 0, done.stdout + done.stderr
    assert _SKIP_LINE in done.stdout + done.stderr


def _run_like_git(command: str, cwd: Path, env: dict) -> subprocess.CompletedProcess:
    """Run a config-registered hook command the way git does: through `sh -c`, with the hook's arguments as "$@"."""
    return subprocess.run(["sh", "-c", f'{command} "$@"', command], cwd=cwd, capture_output=True, text=True, env=env)


def test_the_registered_config_command_run_through_a_shell_skips_or_reaches_prek(repo, tmp_path):
    copy = _removable_prek(tmp_path)
    assert _install(repo, form="config", prek=copy).returncode == 0
    (command,) = _git(repo, "config", "--get", installer.CONFIG_COMMAND).stdout.splitlines()
    assert command.startswith("exec sh ") and str(_hook(repo, "prek-guard")) in command and command.endswith(" --")
    reached = _run_like_git(command, repo, _env())
    assert reached.returncode == 0 and _SKIP_LINE not in reached.stdout + reached.stderr, reached.stdout + reached.stderr
    copy.unlink()
    skipped = _run_like_git(command, repo, _bare_env())
    assert skipped.returncode == 0 and _SKIP_LINE in skipped.stdout, skipped.stdout + skipped.stderr


def test_control_a_hook_without_the_launcher_and_no_prek_does_fail_every_commit(repo, tmp_path):
    """Proves the skip test discriminates: prek's own hook, with prek gone, exits non-zero ('prek: not found')."""
    copy = _removable_prek(tmp_path)
    subprocess.run([str(copy), "install", "--hook-type", "pre-commit", "--allow-missing-config"], cwd=repo, check=True, capture_output=True)
    copy.unlink()
    (repo / "src" / "b.py").write_text("x = 2\n")
    _git(repo, "add", "src/b.py")
    blocked = _commit(repo, "x", env=_bare_env())
    assert blocked.returncode != 0


# The guard the installer inserted into prek 0.5 shims before TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6.
_OLD_GUARD = (
    "# guard added by codebase/hooks/install_git_hooks.py (TCK-20261003-PREK-GIT-HOOKS-OPT-IN): never block a commit because prek is missing\n"
    'if ! command -v "$PREK" >/dev/null 2>&1; then\n'
    f'    echo "{_SKIP_LINE}"\n'
    "    exit 0\n"
    "fi\n"
)


@pytest.mark.parametrize("guarded", [True, False], ids=["guarded-0.5-shim", "plain-prek-shim"])
def test_an_older_shim_is_reinstalled_in_place_to_launch_through_the_guard(repo, guarded):
    """An old shim stays a shim even where git supports config hooks (the forced 2.56), and is migrated once."""
    subprocess.run([str(_PREK), "install", "--scope", "repo", "--hook-type", "pre-commit", "--allow-missing-config"],
                   cwd=repo, check=True, capture_output=True, env=_forced_env(repo, "shim"))
    shim = _hook(repo, "pre-commit")
    if guarded:
        shim.write_text(shim.read_text().replace('\nexec "$PREK"', "\n" + _OLD_GUARD + '\nexec "$PREK"', 1))
    assert _registered(repo) == ("shim", False)
    upgraded = _install(repo, form="config")
    assert "pre-commit: prek hook (shim) reinstalled to launch through the guard" in upgraded.stdout, upgraded.stderr
    assert _registered(repo) == ("shim", True) and "guard added by" not in shim.read_text() and _config_lines(repo) == []
    once = _snapshot(repo)
    again = _install(repo, form="config")
    assert _snapshot(repo) == once and "already installed (shim), unchanged" in again.stdout


def test_a_plain_config_registration_is_repointed_at_the_guard_once(repo):
    subprocess.run([str(_PREK), "install", "--scope", "repo", "--hook-type", "pre-commit", "--allow-missing-config"],
                   cwd=repo, check=True, capture_output=True, env=_forced_env(repo, "config"))
    assert _registered(repo) == ("config", False)
    upgraded = _install(repo, form="config")
    assert "pre-commit: prek hook (config) reinstalled to launch through the guard" in upgraded.stdout, upgraded.stderr
    assert _registered(repo) == ("config", True)
    assert _git(repo, "config", "--get-all", installer.CONFIG_MANAGED).stdout.splitlines() == ["pre-commit"]


def test_an_unrecognised_hook_format_is_removed_again_instead_of_left_unguarded(repo, tmp_path):
    """If a future prek writes a hook that does not launch through the guard, install fails and leaves nothing behind."""
    fake = tmp_path / "fake-prek"
    fake.write_text(textwrap.dedent("""\
        #!/bin/sh
        # Stands in for a prek that ignores --hook-command.
        hook="$(git rev-parse --git-path hooks)/pre-commit"
        case "$1" in
          install) printf '#!/bin/sh\\n# File generated by prek: new format\\nrun-something-else\\n' > "$hook"; chmod +x "$hook"; echo "Installed Git hook";;
          uninstall) rm -f "$hook"; echo "Uninstalled";;
        esac
        """))
    fake.chmod(0o755)
    done = _install(repo, prek=fake)
    assert done.returncode == 2 and "unrecognised prek hook" in done.stderr
    assert not _hook(repo, "pre-commit").exists(), "the unguarded hook must not stay behind"
    assert not _hook(repo, "prek-guard").exists()


def test_a_foreign_prek_guard_file_is_never_overwritten(repo):
    _hook(repo, "prek-guard").write_text("#!/bin/sh\necho mine\n")
    done = _install(repo)
    assert done.returncode == 2 and "was not written by this installer" in done.stderr
    assert _hook(repo, "prek-guard").read_text() == "#!/bin/sh\necho mine\n"
    assert _registered(repo) == (None, False), "prek is not run"
    _install(repo, "uninstall")
    assert _hook(repo, "prek-guard").read_text() == "#!/bin/sh\necho mine\n"


def test_a_new_violation_still_blocks_when_the_config_and_prek_are_both_present(repo, form):
    _commits_run(form)
    _install(repo, form=form)
    (repo / "src" / "b.py").write_text(_BARE)
    _git(repo, "add", "src/b.py")
    done = _commit(repo, "violation")
    assert done.returncode != 0 and "NEW violations (no baseline row)" in done.stdout + done.stderr


# ── static: the config and the opt-in rule ────────────────────────────────────


def test_the_config_lists_exactly_the_two_local_system_hooks():
    config = yaml.safe_load((_REPO / ".pre-commit-config.yaml").read_text())
    assert config["minimum_prek_version"] == "0.5.4"
    (local,) = config["repos"]
    assert local["repo"] == "local"
    hooks = {h["id"]: h for h in local["hooks"]}
    assert set(hooks) == {"code-health-ratchet", "uv-lock-check"}
    assert all(h["language"] == "system" for h in hooks.values()), "no environment build, no network"
    assert hooks["code-health-ratchet"]["files"] == r"^src/.*\.py$"
    assert all(h["verbose"] is True for h in hooks.values()), "a skip line from a passing hook must stay visible"
    assert hooks["uv-lock-check"]["files"] == r"^(pyproject\.toml|uv\.lock)$" and hooks["uv-lock-check"]["pass_filenames"] is False
    assert "uv lock --check --offline" in (_REPO / "codebase" / "hooks" / "uv_lock_pre_commit.sh").read_text(), "a commit never waits for the network"


def test_the_makefile_targets_only_call_the_installer_and_name_the_risk():
    text = (_REPO / "Makefile").read_text()
    install = next(l for l in text.splitlines() if l.startswith("install-prek-hooks:"))
    assert "OPT-IN" in install and "EVERY worktree" in install
    assert "$(PYTHON3) -m codebase.hooks.install_git_hooks install" in text and "$(PYTHON3) -m codebase.hooks.install_git_hooks uninstall" in text
    assert "OVERWRITES" in next(l for l in text.splitlines() if l.startswith("install-hooks:"))


def test_nothing_installs_hooks_implicitly():
    """No other Makefile target, script, workflow or Claude Code configuration may install or depend on the hooks."""
    lines = (_REPO / "Makefile").read_text().splitlines()
    for line in lines:
        if line.startswith(("install-prek-hooks:", "uninstall-prek-hooks:", "install-hooks:", ".PHONY")) or line.startswith("\t") or ":" not in line:
            continue
        dependencies = line.split(":", 1)[1].split("##")[0]
        assert "install-prek-hooks" not in dependencies and "install-hooks" not in dependencies, line
    for name in ("install:", "install-py:"):
        assert "hooks" not in next(l for l in lines if l.startswith(name)).split("##")[0]
    needles = ("install-prek-hooks", "install_git_hooks", "prek install")
    scanned = [p for pattern in (".github/workflows/*.yml", "tools/**/*.sh", "tools/**/*.py", ".claude/settings*.json")
               for p in _REPO.glob(pattern)]
    def code(path: Path) -> str:  # comments may name the opt-in target; only executable lines count
        return "\n".join(l for l in path.read_text(errors="replace").splitlines() if not l.lstrip().startswith("#"))

    offenders = [p.relative_to(_REPO).as_posix() for p in scanned
                 if p.name != "install_git_hooks.py" and any(n in code(p) for n in needles)]
    assert offenders == [], offenders
    recipe_lines = [l for l in lines if l.startswith("\t") and any(n in l for n in needles)]
    assert recipe_lines == ["\t$(PYTHON3) -m codebase.hooks.install_git_hooks install", "\t$(PYTHON3) -m codebase.hooks.install_git_hooks uninstall"]
