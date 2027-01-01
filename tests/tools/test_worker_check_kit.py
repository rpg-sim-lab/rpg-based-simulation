"""The worker's queue kit and the ubuntu test script (TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET).

``systemd-run`` is a stub that runs what follows ``--``; git and bubblewrap are real, in a scratch repository.
"""
from __future__ import annotations

import fcntl
import importlib.util
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.tools.host_queue_support import CFG, REPO
from tools.sessions.host_queue import classify

KIT = REPO / "tools/sessions/host_queue/worker_check_kit.sh"
SCRIPT = REPO / "tools/sessions/worker_tests.sh"
MYPY_SCRIPT = REPO / "tools/sessions/worker_mypy.sh"
GATE = "busy_gate_with_light_jobs.sh"
STUB_SYSTEMD_RUN = '#!/usr/bin/env bash\nwhile [ "$1" != -- ]; do shift; done\nshift\nexec "$@"\n'
OUTSIDE = "outside_the_job_folder"
Job = tuple[Callable[..., subprocess.CompletedProcess[str]], Path]  # the ``job`` fixture: run the kit, its folder


def _can_confine() -> bool:
    if not shutil.which("bwrap"):
        return False
    probe = ["bwrap", "--ro-bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "true"]
    return subprocess.run(probe, capture_output=True).returncode == 0


needs_bwrap = pytest.mark.skipif(not _can_confine(), reason="bubblewrap cannot run here")
needs_mypy = pytest.mark.skipif(importlib.util.find_spec("mypy") is None, reason="mypy is not installed")

# stands in for the CI gate, which has its own tests: drops the listed known errors, returns 0 or 1
STUB_MYPY_GATE = (
    "import pathlib\nimport sys\n\n"
    "known = pathlib.Path('known_errors.txt').read_text().splitlines()\n"
    "lines = pathlib.Path(sys.argv[sys.argv.index('--mypy-output') + 1]).read_text().splitlines()\n"
    "new = [line for line in lines if ': error:' in line and not any(k in line for k in known)]\n"
    "print('\\n'.join(new))\n"
    "sys.exit(1 if new else 0)\n")


def _git(tree: Path, *args: str) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(["git", "-C", str(tree), *args], check=True, capture_output=True, text=True,
                          env=env).stdout.strip()


def _stubs(tmp_path: Path) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stub = bin_dir / "systemd-run"
    stub.write_text(STUB_SYSTEMD_RUN, encoding="utf-8")
    stub.chmod(0o755)
    return bin_dir


@pytest.fixture
def job(tmp_path):
    """A scratch repository, a job folder holding a copy of the kit, a no-op gate and a stub systemd-run."""
    repo = tmp_path / "repo"
    files = {
        "tests/unit/test_good.py": "def test_good():\n    pass\n",
        "tests/unit/test_empty.py": "",
        "tests/unit/test_tmp.py": "def test_tmp(tmp_path):\n    (tmp_path / 'big').write_text('x')\n",
        "keeps.py": "import pathlib\n\npathlib.Path('/tmp/result.txt').write_text('measured')\n",
        "tests/unit/test_bad.py": "def test_bad():\n    assert False\n",
        "tests/unit/test_writes.py": (
            "import pathlib\n\nimport pytest\n\n\ndef test_writes():\n"
            "    with pytest.raises(OSError):\n"
            f"        pathlib.Path({str(REPO / OUTSIDE)!r}).write_text('x')\n"
            "    try:  # a job folder under /tmp is a private copy in here: judged from outside\n"
            "        pathlib.Path('../../kit.sh').write_text('x')\n"
            "    except OSError:\n        pass\n"),
        "measure.py": "print('measured')\n",
        "notes.txt": "x\n",
        # a package under a folder without __init__.py, imported by its full name
        "tools/pkg/__init__.py": "",
        "tools/pkg/base.py": "NUMBER = 1\n",
        "tools/pkg/clean.py": "from tools.pkg.base import NUMBER\n\nDOUBLE: int = NUMBER * 2\n",
        "tools/pkg/known.py": "from tools.pkg.base import NUMBER\n\nTEXT: str = NUMBER\n",
        "tools/pkg/new.py": "def f() -> int:\n    return 'b'\n",
        "tools/pkg/broken.py": "def f(:\n",
        "codebase/__init__.py": "",
        "codebase/gates/__init__.py": "",
        "codebase/gates/mypy_gate.py": STUB_MYPY_GATE,
        "known_errors.txt": "tools/pkg/known.py:\n",
    }
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "init"]):
        _git(repo, *args)
    folder = tmp_path / "q1"
    folder.mkdir()
    shutil.copy(KIT, folder / "kit.sh")
    lib = tmp_path / "lib"
    lib.mkdir()
    (lib / GATE).write_text("rpg_host_gate() { return 0; }\n", encoding="utf-8")
    env = {"PATH": f"{_stubs(tmp_path)}{os.pathsep}{os.environ['PATH']}", "HOME": str(tmp_path), "PY": sys.executable,
           "HOST_QUEUE_REPO": str(repo), "QUEUE_LIB": str(lib), "HEAD_WANT": _git(repo, "rev-parse", "HEAD")}

    def run(**wanted: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["bash", str(folder / "kit.sh")], env={**env, **wanted}, capture_output=True, text=True,
                              timeout=300, cwd=folder)

    return run, folder


@pytest.mark.parametrize("wanted,why", [
    ({}, "no part asked"),
    ({"TESTS_WANT": "/etc"}, "absolute path"),
    ({"TESTS_WANT": "tests/../measure.py"}, "with .."),
    ({"RUFF_WANT": "-x"}, "an option"),
    ({"RUFF_WANT": "no/such.py"}, "not at"),
    ({"TESTS_WANT": "tests"}, "never the whole suite"),
    ({"TESTS_WANT": "tests/"}, "never the whole suite"),
    ({"TESTS_WANT": "tests/."}, "with a . part"),
    ({"TESTS_WANT": "tests//"}, "empty part"),
    ({"TESTS_WANT": "measure.py"}, "under tests/"),
    ({"TESTS_WANT": "tests/unit::tests"}, "empty path"),
    ({"MEASURE_WANT": "notes.txt"}, "committed .py"),
    ({"TESTS_WANT": "tests/unit/test_good.py", "MEM_WANT": "4G"}, "MEM_WANT takes only 3G"),
    ({"MEASURE_WANT": "other.py"}, "not at"),
    ({"RUFF_WANT": "measure.py", "HEAD_WANT": "main"}, "full 40-character sha"),
    ({"RUFF_WANT": "measure.py", "HEAD_WANT": "0" * 40}, "is not a commit"),
])
def test_the_kit_refuses_and_runs_nothing(job, wanted, why):
    run, folder = job
    done = run(**wanted)
    assert done.returncode == 21 and why in done.stdout.splitlines()[-1], done.stdout + done.stderr
    assert not (folder / "work").exists()


@needs_bwrap
def test_all_passing_parts_give_rc_zero_and_one_verdict_line_and_the_tree_is_removed(job):
    run, folder = job
    done = run(TESTS_WANT="tests/unit/test_good.py", MEASURE_WANT="measure.py")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1].startswith('VERDICT: ruff=- mypy=- tests=0 measure=0 counts="1 passed')
    assert done.stdout.count("VERDICT") == 1 and "measured" in done.stdout
    assert not (folder / "work" / "tree").exists() and (folder / "tests.log").is_file()


@needs_bwrap
@pytest.mark.parametrize("bad,rc", [("", 0), (":tests/unit/test_bad.py", 1)])
def test_only_the_logs_and_what_a_measurement_wrote_stay_after_the_job(job, bad, rc):
    run, folder = job
    done = run(TESTS_WANT="tests/unit/test_tmp.py" + bad, MYPY_WANT="tools/pkg/clean.py", MEASURE_WANT="keeps.py")
    assert done.returncode == rc and done.stdout.splitlines()[-1].startswith("VERDICT: "), done.stdout + done.stderr
    assert sorted(p.relative_to(folder / "work").as_posix() for p in (folder / "work").rglob("*")) == ["tmp", "tmp/result.txt"]
    assert (folder / "tests.log").is_file() and (folder / "mypy.log").is_file()


@needs_bwrap
def test_one_failing_part_fails_the_job_and_the_other_parts_still_run(job):
    run, _ = job
    done = run(TESTS_WANT="tests/unit/test_bad.py:tests/unit/test_good.py", MEASURE_WANT="measure.py")
    assert done.returncode == 1, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1].startswith('VERDICT: ruff=- mypy=- tests=1 measure=0 counts="1 failed, 1 passed')


@needs_bwrap
def test_a_run_in_which_no_test_ran_shows_no_passed_count(job: Job) -> None:
    run, _ = job
    done = run(TESTS_WANT="tests/unit/test_empty.py")
    assert done.returncode == 1, done.stdout + done.stderr
    last = done.stdout.splitlines()[-1]
    assert last.startswith('VERDICT: ruff=- mypy=- tests=5 measure=- counts="') and "passed" not in last


@needs_bwrap
def test_the_tests_run_in_two_processes_and_a_measurement_in_one(job: Job) -> None:
    run, folder = job
    repo = folder.parent / "repo"
    (repo / "tests/unit/test_who.py").write_text(
        "import os\n\n\ndef test_who():\n    assert os.environ['PYTEST_XDIST_WORKER_COUNT'] == '2'\n", encoding="utf-8")
    (repo / "who.py").write_text("import os\n\nprint('workers', os.environ.get('PYTEST_XDIST_WORKER_COUNT'))\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "who runs")
    done = run(TESTS_WANT="tests/unit/test_who.py", MEASURE_WANT="who.py", HEAD_WANT=_git(repo, "rev-parse", "HEAD"))
    assert done.returncode == 0 and "workers None" in done.stdout, done.stdout + done.stderr


# systemd-run ends with the code of the step it ran: 143 when systemd stopped the step for memory, 137 when the kernel killed it
STUB_OUT_OF_MEMORY = (
    '#!/usr/bin/env bash\necho "$@" >>"$HOME/ran"\nlast="$*"\nwhile [ "$1" != -- ]; do shift; done\nshift\n'
    '[[ $last != *" pytest "* ]] || exit %d\nexec "$@"\n')


@needs_bwrap
@pytest.mark.parametrize("code", [143, 137])
@pytest.mark.parametrize("wanted,limit", [({}, "2G"), ({"MEM_WANT": "3G"}, "3G")])
def test_a_test_step_that_runs_out_of_memory_says_so_and_never_passes(job: Job, code: int, wanted: dict[str, str], limit: str) -> None:
    run, folder = job
    (folder.parent / "bin" / "systemd-run").write_text(STUB_OUT_OF_MEMORY % code, encoding="utf-8")
    done = run(TESTS_WANT="tests/unit/test_good.py", MEASURE_WANT="measure.py", **wanted)
    last = done.stdout.splitlines()[-1]
    assert done.returncode == 1 and f"tests={code} " in last and f"OUT OF MEMORY at {limit}" in last and "passed" not in last, done.stdout
    steps = (folder.parent / "ran").read_text(encoding="utf-8").splitlines()
    test_step = next(line for line in steps if " pytest " in line)
    assert f"MemoryMax={limit} " in test_step and "OOMPolicy=stop" in test_step
    assert all("MemoryMax=3G" not in line for line in steps if line is not test_step)  # the value reaches the test step only


@needs_bwrap
def test_a_check_cannot_write_outside_the_work_folder_not_even_the_kit(job):
    run, folder = job
    done = run(TESTS_WANT="tests/unit/test_writes.py")
    assert done.returncode == 0, done.stdout + done.stderr
    assert not (REPO / OUTSIDE).exists() and (folder / "kit.sh").read_bytes() == KIT.read_bytes()


@needs_bwrap
@needs_mypy
def test_mypy_checks_a_package_under_a_folder_without_init(job: Job) -> None:
    """A tools package is checked, not stopped by "found twice"."""
    run, _ = job
    done = run(MYPY_WANT="tools/pkg/clean.py:tools/pkg/base.py")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1] == "VERDICT: ruff=- mypy=0 tests=- measure=-"


@needs_bwrap
@needs_mypy
def test_mypy_errors_the_baseline_knows_do_not_fail_the_job(job: Job) -> None:
    """Only known errors give mypy=0."""
    run, folder = job
    done = run(MYPY_WANT="tools/pkg/known.py:tools/pkg/base.py")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1] == "VERDICT: ruff=- mypy=0 tests=- measure=-"
    assert "tools/pkg/known.py" in (folder / "mypy.log").read_text(encoding="utf-8")


@needs_bwrap
@needs_mypy
def test_a_new_mypy_error_fails_the_job_and_only_it_is_shown(job: Job) -> None:
    """One new error gives mypy=1 and the known one is not printed."""
    run, _ = job
    done = run(MYPY_WANT="tools/pkg/known.py:tools/pkg/new.py")
    assert done.returncode == 1, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1] == "VERDICT: ruff=- mypy=1 tests=- measure=-"
    assert "tools/pkg/new.py" in done.stdout and "tools/pkg/known.py" not in done.stdout


@needs_bwrap
@needs_mypy
def test_mypy_that_cannot_check_is_never_a_pass_and_is_not_filtered(job: Job) -> None:
    """A mypy code of 2 is kept."""
    run, folder = job
    done = run(MYPY_WANT="tools/pkg/broken.py")
    assert done.returncode == 1, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1] == "VERDICT: ruff=- mypy=2 tests=- measure=-"
    assert "tools/pkg/broken.py" in done.stdout and not (folder / "mypy_new.log").exists()


@needs_bwrap
def test_a_missing_mypy_is_never_a_pass(job: Job) -> None:
    """mypy missing ends with rc 1 like found errors, but with no error line: nothing was checked."""
    run, folder = job
    repo = folder.parent / "repo"
    # found before any installed mypy, since the tree leads sys.path: the same output and code as a missing module
    (repo / "mypy.py").write_text(
        "import sys\n\nprint('python3: No module named mypy', file=sys.stderr)\nsys.exit(1)\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "no mypy")
    done = run(MYPY_WANT="tools/pkg/clean.py", HEAD_WANT=_git(repo, "rev-parse", "HEAD"))
    assert done.returncode == 1, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1] == "VERDICT: ruff=- mypy=2 tests=- measure=-"
    assert "No module named mypy" in done.stdout and not (folder / "mypy_new.log").exists()


def test_the_planner_path_reader_accepts_the_kit():
    analysis = classify.analyze(KIT.read_text(encoding="utf-8"), CFG, REPO)
    assert analysis.refusals == [] and analysis.rpg_reasons == []
    inner = {w for s in analysis.steps for w in s.words}
    assert {"python3", "pytest", "mypy", "ruff"} <= inner  # read behind bwrap, not skipped


@pytest.mark.parametrize("old, new", [
    ("set -u\n", "set -u\nMEM_WANT=9G\n"),
    ("set -u\n", "set -u\nexport MEM_WANT=9G\n"),
    ("set -u\n", "set -u\nread -r MEM_WANT <<<9G\n"),
    ("WCK_INNER=1 timeout", "WCK_INNER=1 MEM_WANT=9G timeout"),
    ("set -u\n", "set -u\n# any other text\n"),
])
def test_a_changed_copy_of_the_kit_has_no_readable_memory_limit(old: str, new: str) -> None:
    """A copy could set MEM_WANT itself, in more ways than a reader can list."""
    text = KIT.read_text(encoding="utf-8")
    assert old in text
    analysis = classify.analyze(text.replace(old, new, 1), CFG, REPO)
    assert any("MemoryMax" in r for r in analysis.refusals), analysis.refusals


# ---- worker_tests.sh ---------------------------------------------------------------------------------

@pytest.fixture
def ubuntu(tmp_path):
    """A worktree with one test, a temporary root and a stub systemd-run that records the command it was given."""
    tree = tmp_path / "wt"
    (tree / "tests").mkdir(parents=True)
    (tree / "tests" / "test_x.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
    (tree / "src").mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    ran = tmp_path / "ran"
    stub = bin_dir / "systemd-run"
    stub.write_text(f'#!/usr/bin/env bash\nprintf "%s\\n" "$@" > "{ran}"\nexit 1\n', encoding="utf-8")
    stub.chmod(0o755)
    tmp_root = tmp_path / "pt"
    tmp_root.mkdir()
    (tmp_root / "keep").mkdir()
    env = {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "PY": sys.executable, "WORKER_TEST_TMP": str(tmp_root)}

    def run(*paths: str, **changes: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([str(SCRIPT), str(tree), *paths], env={**env, **changes}, capture_output=True,
                              text=True, timeout=60)  # by its path, as the worker calls it

    return run, ran, tmp_root


def test_the_script_runs_pytest_capped_and_removes_only_its_own_folder(ubuntu):
    run, ran, tmp_root = ubuntu
    done = run("tests/test_x.py")
    words = ran.read_text(encoding="utf-8").split("\n")
    assert done.returncode == 1  # pytest's rc, from the stub
    assert {"MemoryMax=3G", "MemorySwapMax=0", "pytest", "tests/test_x.py", "-n", "2"} <= set(words)
    assert "no:logging" not in words
    assert sorted(p.name for p in tmp_root.iterdir()) == ["keep", "worker_tests.lock"]


@pytest.mark.parametrize("paths,changes", [
    (("-x", "tests/test_x.py"), {}), (("tests/test_x.py", "--basetemp=/x"), {}), (("src",), {}), (("tests",), {}),
    (("tests/../src",), {}), (("/etc",), {}), ((), {}), (("tests/test_x.py",), {"PY": ""}),
    (("tests/test_x.py",), {"WORKER_TEST_TMP": ""}),
])
def test_the_script_refuses_and_runs_nothing(ubuntu, paths, changes):
    run, ran, _ = ubuntu
    done = run(*paths, **changes)
    assert done.returncode == 2 and "REFUSED" in done.stdout and not ran.exists()


def test_a_second_run_at_once_is_refused(ubuntu):
    run, ran, tmp_root = ubuntu
    holder = subprocess.Popen(["flock", str(tmp_root / "worker_tests.lock"), "-c", "echo held; sleep 30"],
                              stdout=subprocess.PIPE, text=True, start_new_session=True)
    try:
        assert holder.stdout is not None and holder.stdout.readline().strip() == "held"
        done = run("tests/test_x.py")
        assert done.returncode == 2 and "holds" in done.stdout and not ran.exists()
    finally:
        os.killpg(holder.pid, 9)
        holder.wait()


# ---- worker_mypy.sh ----------------------------------------------------------------------------------

@pytest.fixture
def typed(tmp_path):
    """Run worker_mypy.sh on a tree with the gate file and a stub systemd-run that ends with `rc`."""
    tree, bin_dir, tmp_root = tmp_path / "wt", tmp_path / "bin", tmp_path / "pt"
    (tree / "codebase/gates").mkdir(parents=True)
    (tree / "codebase/gates/mypy_gate.py").write_text("", encoding="utf-8")
    bin_dir.mkdir()
    ran = tmp_path / "ran"

    def run(*args: str, rc: int = 0, **changes: str) -> subprocess.CompletedProcess[str]:
        stub = bin_dir / "systemd-run"
        stub.write_text(f'#!/usr/bin/env bash\nprintf "%s\\n" "$@" "$PWD" "$MYPY_CACHE_DIR" > "{ran}"\nexit {rc}\n',
                        encoding="utf-8")
        stub.chmod(0o755)
        env = {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "PY": sys.executable,
               "WORKER_TEST_TMP": str(tmp_root), **changes}
        return subprocess.run([str(MYPY_SCRIPT), *(args or (str(tree),))], env=env, capture_output=True, text=True,
                              timeout=60)

    return run, ran, tree, tmp_root


@pytest.mark.parametrize("rc,wanted", [(0, 0), (1, 1), (2, 2), (137, 2)])
def test_the_type_check_runs_the_ci_gate_capped_and_never_passes_unchecked(typed, rc, wanted):
    run, ran, tree, tmp_root = typed
    done = run(rc=rc)
    words = ran.read_text(encoding="utf-8").split("\n")
    assert done.returncode == wanted and ("NOT CHECKED" in done.stdout) == (wanted == 2)
    assert {"MemoryMax=2G", "MemorySwapMax=0", "codebase.gates.mypy_gate", str(tree), str(tmp_root / "mypy_cache")} <= set(words)


@pytest.mark.parametrize("args,changes", [(("/",), {}), (("/none",), {}), (("/", "--x"), {}), ((), {"PY": ""}),
                                          ((), {"WORKER_TEST_TMP": ""})])
def test_the_type_check_refuses_and_runs_nothing(typed, args, changes):
    run, ran, _, _ = typed
    done = run(*args, **changes)
    assert done.returncode == 2 and "REFUSED" in done.stdout and not ran.exists()


def test_the_type_check_is_refused_while_a_test_run_holds_the_lock(typed):
    run, ran, _, tmp_root = typed
    tmp_root.mkdir()
    with (tmp_root / "worker_tests.lock").open("a") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        done = run()
    assert done.returncode == 2 and "holds" in done.stdout and not ran.exists()
