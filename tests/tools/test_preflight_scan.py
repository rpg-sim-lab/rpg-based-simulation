"""Tests for tools/sessions/preflight_scan.py and preflight_run.py (TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT).

Every case plants a tiny repository under tmp_path; nothing here imports or runs the planted code.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tools.sessions import preflight_run
from tools.sessions.preflight_scan import RepoScan, main


def _plant(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _scan(root: Path) -> dict[str, object]:
    return RepoScan(root).scan()


def _excluded(result: dict[str, object]) -> dict[str, list[str]]:
    entries = result["excluded"]
    assert isinstance(entries, list)
    return {entry["path"]: entry["reasons"] for entry in entries}


BASE = {"tools/__init__.py": "", "src/__init__.py": "", "src/x.py": "VALUE = 1\n", "tests/tools/__init__.py": ""}


def test_plain_test_is_allowlisted(tmp_path: Path) -> None:
    """Plain test is allowlisted."""
    _plant(tmp_path, {**BASE, "tools/helper.py": "import json\n", "tests/tools/test_a.py": "import json\nfrom tools import helper\n"})
    result = _scan(tmp_path)
    assert result["allowlisted"] == ["tests/tools/test_a.py"]
    assert result["excluded"] == []


def test_direct_src_import_is_excluded(tmp_path: Path) -> None:
    """Direct src import is excluded."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "from src.x import VALUE\n"})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_transitive_src_import_is_excluded_with_chain(tmp_path: Path) -> None:
    """Transitive src import is excluded with chain."""
    _plant(
        tmp_path,
        {
            **BASE,
            "tools/b.py": "import src.x\n",
            "tools/a.py": "from tools import b\n",
            "tests/tools/test_a.py": "import tools.a\n",
        },
    )
    result = _scan(tmp_path)
    assert result["allowlisted"] == []
    reasons = _excluded(result)["tests/tools/test_a.py"]
    assert any("tools/a.py -> tools/b.py -> import src.x" in reason for reason in reasons)


def test_relative_import_chain_reaches_src(tmp_path: Path) -> None:
    """Relative import chain reaches src."""
    _plant(
        tmp_path,
        {**BASE, "tools/pkg/__init__.py": "", "tools/pkg/c.py": "from src import x\n", "tools/pkg/d.py": "from . import c\n",
         "tests/tools/test_a.py": "from tools.pkg import d\n"},
    )
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_parent_package_init_is_part_of_the_closure(tmp_path: Path) -> None:
    """Parent package init is part of the closure."""
    _plant(tmp_path, {**BASE, "tools/pkg/__init__.py": "import src.x\n", "tools/pkg/leaf.py": "", "tests/tools/test_a.py": "import tools.pkg.leaf\n"})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_package_without_init_is_followed(tmp_path: Path) -> None:
    """Package without init is followed."""
    _plant(tmp_path, {**BASE, "tools/bare/mod.py": "import src.x\n", "tests/tools/test_a.py": "from tools.bare import mod\n"})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_conftest_import_excludes_every_test_beneath_it(tmp_path: Path) -> None:
    """Conftest import excludes every test beneath it."""
    _plant(tmp_path, {**BASE, "tests/conftest.py": "from src.x import VALUE\n", "tests/tools/test_a.py": "import json\n"})
    entry = _excluded(_scan(tmp_path))
    assert "tests/tools/test_a.py" in entry
    assert entry["tests/tools/test_a.py"][0].startswith("conftest tests/conftest.py: reaches src")


def test_transitive_conftest_import_excludes(tmp_path: Path) -> None:
    """Transitive conftest import excludes."""
    _plant(tmp_path, {**BASE, "tools/b.py": "import src.x\n", "tests/tools/conftest.py": "import tools.b\n", "tests/tools/test_a.py": ""})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_clean_conftest_keeps_test_allowlisted(tmp_path: Path) -> None:
    """Clean conftest keeps test allowlisted."""
    _plant(tmp_path, {**BASE, "tests/tools/conftest.py": "import os\n", "tests/tools/test_a.py": "import json\n"})
    assert _scan(tmp_path)["allowlisted"] == ["tests/tools/test_a.py"]


@pytest.mark.parametrize(
    "body",
    [
        "import importlib\nimportlib.import_module('src.x')\n",
        "__import__('src.x')\n",
        "import runpy\nrunpy.run_module('src.x')\n",
        "import pytest\npytest.importorskip('numpy')\n",
        "import subprocess, sys\nsubprocess.run([sys.executable, '-m', 'tools.a'])\n",
        "import subprocess\nsubprocess.run(['python3', 'x.py'])\n",
        "import numpy\n",
        "pytest_plugins = ['x']\n",
    ],
)
def test_unknown_constructs_disqualify(tmp_path: Path, body: str) -> None:
    """Unknown constructs disqualify."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": body})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_dynamic_import_in_closure_module_disqualifies(tmp_path: Path) -> None:
    """Dynamic import in closure module disqualifies."""
    _plant(tmp_path, {**BASE, "tools/loader.py": "import importlib\nimportlib.import_module('anything')\n", "tests/tools/test_a.py": "import tools.loader\n"})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_non_python_subprocess_is_not_disqualifying(tmp_path: Path) -> None:
    """Non python subprocess is not disqualifying."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "import subprocess\nsubprocess.run(['git', 'status'])\n"})
    assert _scan(tmp_path)["allowlisted"] == ["tests/tools/test_a.py"]


@pytest.mark.parametrize(
    "body",
    [
        "cmd = ['git']\nimport subprocess\nsubprocess.run(cmd)\n",
        "import subprocess\nsubprocess.run(['bash', '-c', 'x'])\n",
        "import subprocess\nsubprocess.run(['make', '-n'])\n",
        "import subprocess\nsubprocess.run('git status', shell=True)\n",
        "import subprocess\nsubprocess.run(['git'], executable='x')\n",
        "import subprocess as sp\nsp.check_output(['node', 'x'])\n",
        "from subprocess import run\nrun(['sh'])\n",
        "import subprocess\nrunner = subprocess.run\n",
        "import subprocess\nsubprocess.getoutput('git status')\n",
        "import os\nos.system('git status')\n",
        "import os\nos.popen('x')\n",
        "import os\nos.execv('x', [])\n",
        "import asyncio\nasyncio.create_subprocess_exec('git')\n",
        "import multiprocessing\n",
        "from concurrent.futures import ProcessPoolExecutor\n",
    ],
)
def test_process_launch_off_the_allowed_list_disqualifies(tmp_path: Path, body: str) -> None:
    """Process launch off the allowed list disqualifies."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": body})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


@pytest.mark.parametrize(
    "body",
    [
        "import subprocess\nsubprocess.run(['git', 'log'] + ['-1'], check=True)\n",
        "import subprocess\nsubprocess.Popen(args=('sleep', '1'), stdout=subprocess.PIPE)\n",
        "def go(runner):\n    runner.run(['bash'])\n",
        "import subprocess\ndef go(child: subprocess.Popen[str]) -> subprocess.Popen: ...\n",
    ],
)
def test_allowed_program_or_unrelated_run_keeps_test_allowlisted(tmp_path: Path, body: str) -> None:
    """Allowed program or unrelated run keeps test allowlisted."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": body})
    assert _scan(tmp_path)["allowlisted"] == ["tests/tools/test_a.py"]


@pytest.mark.parametrize("statement", ["import helper", "from helper import VALUE", "import kit.helper"])
def test_bare_name_import_after_sys_path_insert_is_followed(tmp_path: Path, statement: str) -> None:
    """Bare name import after sys path insert is followed."""
    helper = "tools/group-a/kit/helper.py" if "kit." in statement else "tools/group-a/helper.py"
    _plant(tmp_path, {**BASE, helper: "import src.x\nVALUE = 1\n", "tests/tools/test_a.py": f"{statement}\n"})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_module_loaded_from_a_file_location_disqualifies(tmp_path: Path) -> None:
    """Module loaded from a file location disqualifies."""
    body = "import importlib.util\nimportlib.util.spec_from_file_location('a', 'b')\n"
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": body})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


@pytest.mark.parametrize(
    "body",
    [
        "HOOK = '.git/hooks/post-commit'\n",
        "HOOK = 'Pre-Push'\n",
        "HOOK = '.git/hooks/update'\n",
        "ARGS = ['-c', 'core.hooksPath=x']\n",
        "ARGS = ['config', 'merge.mine.driver', 'sh']\n",
        "ARGS = ['-c', 'filter.x.smudge=sh']\n",
    ],
)
def test_git_started_programs_disqualify(tmp_path: Path, body: str) -> None:
    """Git started programs disqualify."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": body})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_the_word_update_alone_is_not_a_hook(tmp_path: Path) -> None:
    """The word update alone is not a hook."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "KIND = 'update'\n"})
    assert _scan(tmp_path)["allowlisted"] == ["tests/tools/test_a.py"]


def test_hook_name_in_a_docstring_is_prose(tmp_path: Path) -> None:
    """Hook name in a docstring is prose."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "def test_a():\n    \"\"\"post-commit\"\"\"\n"})
    assert _scan(tmp_path)["allowlisted"] == ["tests/tools/test_a.py"]


LAZY_SRC = "def load():\n    import src.x\n"


def test_root_conftest_function_body_import_does_not_count(tmp_path: Path) -> None:
    """Root conftest function body import does not count."""
    body = LAZY_SRC + "def helper(run_module):\n    run_module()\n"
    _plant(tmp_path, {**BASE, "tests/conftest.py": body, "tests/tools/test_a.py": ""})
    assert _scan(tmp_path)["allowlisted"] == ["tests/tools/test_a.py"]


def test_root_exception_applies_to_the_root_conftest_only(tmp_path: Path) -> None:
    """Root exception applies to the root conftest only."""
    _plant(tmp_path, {**BASE, "tests/tools/conftest.py": LAZY_SRC, "tests/tools/test_a.py": ""})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


@pytest.mark.parametrize(
    "body",
    [
        "import src.x\n",
        "if True:\n    import src.x\n",
        "try:\n    import src.x\nexcept ImportError:\n    pass\n",
        "class C:\n    import src.x\n",
        "import runpy\nrunpy.run_module('src.x')\n",
    ],
)
def test_load_time_import_in_root_conftest_excludes_all(tmp_path: Path, body: str) -> None:
    """Load time import in root conftest excludes all."""
    _plant(tmp_path, {**BASE, "tests/conftest.py": body, "tests/tools/test_a.py": ""})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


REPO_ROOT = Path(__file__).resolve().parents[2]


def _run_under_real_root_conftest(root: Path, body: str, *options: str) -> subprocess.CompletedProcess[str]:
    """Run one planted test with a copy of the repository's root conftest and the src block on."""
    probe = "def count_drain_workers():\n    return 0\n"
    _plant(root, {**BASE, "pytest.ini": "[pytest]\n", "tests/__init__.py": "", "tests/tools/memory_probe.py": probe, "tests/tools/test_x.py": body})
    shutil.copy(REPO_ROOT / "tests" / "conftest.py", root / "tests" / "conftest.py")
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *options, "tests/tools/test_x.py"],
        cwd=root, env={**os.environ, "RPG_BLOCK_SRC_IMPORT": "1"}, capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize(
    "body",
    [
        "def test_x():\n    import src.x\n",
        "def test_x():\n    try:\n        import src.x\n    except ImportError:\n        pass\n",
        "import pytest\n@pytest.fixture\ndef value():\n    try:\n        from src.x import VALUE\n    except ImportError:\n        return 1\n\ndef test_x(value):\n    pass\n",
    ],
    ids=["in-body", "caught", "via-fixture"],
)
def test_src_block_fails_the_session(tmp_path: Path, body: str) -> None:
    """Src block fails the session."""
    result = _run_under_real_root_conftest(tmp_path, body)
    assert result.returncode != 0, result.stdout
    assert "BLOCKED src import: src during tests/tools/test_x.py::test_x" in result.stdout


def test_src_block_fails_at_once_when_src_is_already_loaded(tmp_path: Path) -> None:
    """Src block fails at once when src is already loaded."""
    _plant(tmp_path, {"early.py": "import src.x\n"})
    result = _run_under_real_root_conftest(tmp_path, "def test_x():\n    pass\n", "-p", "early")
    assert result.returncode != 0
    assert "already imported" in result.stdout + result.stderr


def test_src_block_lets_a_src_free_test_pass(tmp_path: Path) -> None:
    """Src block lets a src free test pass."""
    result = _run_under_real_root_conftest(tmp_path, "def test_x():\n    pass\n")
    assert result.returncode == 0, result.stdout + result.stderr


def test_unparseable_file_is_excluded(tmp_path: Path) -> None:
    """Unparseable file is excluded."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "def broken(:\n"})
    assert "tests/tools/test_a.py" in _excluded(_scan(tmp_path))


def test_import_cycle_terminates(tmp_path: Path) -> None:
    """Import cycle terminates."""
    _plant(tmp_path, {**BASE, "tools/p.py": "import tools.q\n", "tools/q.py": "import tools.p\n", "tests/tools/test_a.py": "import tools.p\n"})
    assert _scan(tmp_path)["allowlisted"] == ["tests/tools/test_a.py"]


def test_output_is_stable_and_sorted(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Output is stable and sorted."""
    _plant(tmp_path, {**BASE, "tests/tools/test_b.py": "", "tests/tools/test_a.py": "", "tests/tools/test_c.py": "import src.x\n"})
    assert main(["--root", str(tmp_path)]) == 0
    first = capsys.readouterr().out
    assert main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == first
    assert _scan(tmp_path)["allowlisted"] == ["tests/tools/test_a.py", "tests/tools/test_b.py"]


def test_scan_writes_nothing(tmp_path: Path) -> None:
    """Scan writes nothing."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "import json\n"})
    before = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))
    _scan(tmp_path)
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*")) == before


def test_runner_refuses_empty_list(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Runner refuses empty list."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "import src.x\n"})
    assert preflight_run.main(["--root", str(tmp_path)]) == 2
    assert "allowlist is empty" in capsys.readouterr().out


def test_runner_refuses_while_gate_is_busy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Runner refuses while gate is busy."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "import json\n"})
    monkeypatch.setattr(preflight_run, "gate_is_busy", lambda: True)
    started: list[object] = []
    monkeypatch.setattr(preflight_run.subprocess, "run", lambda *a, **k: started.append(a))
    assert preflight_run.main(["--root", str(tmp_path)]) == 2
    assert started == []


def test_runner_command_is_capped_and_lists_only_allowlisted(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Runner command is capped and lists only allowlisted."""
    _plant(tmp_path, {**BASE, "tests/tools/test_a.py": "import json\n", "tests/tools/test_b.py": "import src.x\n"})
    assert preflight_run.main(["--root", str(tmp_path), "--dry-run", "--timeout", "30"]) == 0
    command = capsys.readouterr().out
    assert command.startswith("timeout -k 10 30 nice -n 19 env PY=")
    assert "RPG_BLOCK_SRC_IMPORT=1" in command
    assert "RPG_LIGHT_CACHE_DIR=" in command
    assert "rpg_light.sh" in command
    assert "tests/tools/test_a.py" in command
    assert "test_b.py" not in command


TWO_LISTED = {**BASE, "tests/tools/test_a.py": "", "tests/tools/test_b.py": "", "tests/tools/test_c.py": "import src.x\n"}


def test_runner_runs_a_named_listed_file_alone(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Runner runs a named listed file alone."""
    _plant(tmp_path, TWO_LISTED)
    assert preflight_run.main(["--root", str(tmp_path), "--dry-run", "tests/tools/test_a.py"]) == 0
    command = capsys.readouterr().out
    assert command.startswith("timeout -k 10 120 ")
    assert command.rstrip().endswith("-q tests/tools/test_a.py")


def test_runner_full_list_gets_the_longer_timeout(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Runner full list gets the longer timeout."""
    _plant(tmp_path, TWO_LISTED)
    assert preflight_run.main(["--root", str(tmp_path), "--dry-run"]) == 0
    command = capsys.readouterr().out
    assert command.startswith("timeout -k 10 240 ")
    assert command.rstrip().endswith("-q tests/tools/test_a.py tests/tools/test_b.py")


@pytest.mark.parametrize(
    ("name", "reason"),
    [("tests/tools/test_c.py", "reaches src"), ("tests/tools/test_gone.py", "no such file"), ("src/x.py", "not a test_*.py")],
)
def test_runner_refuses_the_whole_call_for_one_unlisted_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], name: str, reason: str
) -> None:
    """Runner refuses the whole call for one unlisted name."""
    _plant(tmp_path, TWO_LISTED)
    started: list[object] = []
    monkeypatch.setattr(preflight_run.subprocess, "run", lambda *a, **k: started.append(a))
    assert preflight_run.main(["--root", str(tmp_path), "tests/tools/test_a.py", name]) == 2
    out = capsys.readouterr().out
    assert f"{name}: " in out and reason in out
    assert started == []
