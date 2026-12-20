"""Tests for tools/sessions/preflight_scan.py and preflight_run.py (TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT).

Every case plants a tiny repository under tmp_path; nothing here imports or runs the planted code.
"""

from __future__ import annotations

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
    assert command.startswith("timeout 30 nice -n 19 env PY=")
    assert "rpg_light.sh" in command
    assert "tests/tools/test_a.py" in command
    assert "test_b.py" not in command
