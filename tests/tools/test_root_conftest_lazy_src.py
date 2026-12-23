"""TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT: the root tests/conftest.py imports src only when something imports it.

Every test runs a child process, so this file imports no src itself and runs in the light lane. The registry fixtures'
own behaviour in a src-using run is `tests/unit/core/test_root_conftest_registry_isolation.py`.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

# A test file that needs no src and no network: it imports the conftest module itself (so the conftest is read too).
SRC_FREE_TEST = "tests/tools/test_conftest_resource_budget.py"

LIST_SRC_MODULES = "sorted(m for m in sys.modules if m == 'src' or m.startswith('src.'))"


def _child(code: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", "-c", code], cwd=REPO, capture_output=True, text=True, timeout=600)


def test_a_run_of_src_free_tests_imports_no_src() -> None:
    """AC1: pytest runs a src-free test file, fixtures included, and no `src` module is in sys.modules afterwards."""
    code = (
        "import sys, json, pytest\n"
        f"rc = pytest.main(['-q', '-p', 'no:cacheprovider', '--resource-budget', 'off', {SRC_FREE_TEST!r}])\n"
        f"print('RESULT' + json.dumps({{'rc': int(rc), 'src': {LIST_SRC_MODULES}}}))\n"
    )
    done = _child(code)
    result = json.loads(done.stdout.split("RESULT", 1)[1])
    assert result["rc"] == 0, done.stdout[-2000:]
    assert result["src"] == [], "the root conftest or an autouse fixture imported src for a test that does not need it"


def test_the_snapshot_equals_the_old_module_level_computation() -> None:
    """AC2: the canonical registry state, taken at the first src import, is the state the old module-level code built.

    OLD is that code, copied here as it ran before this ticket; NEW imports the conftest first, then src, as a test
    module does. Both print a hash of every canonical dict (key and repr of each value)."""
    hashing = (
        "import hashlib\n"
        "def digest(*dicts):\n"
        "    h = hashlib.sha256()\n"
        "    for d in dicts:\n"
        "        for k in sorted(d, key=str):\n"
        "            h.update(repr((k, repr(d[k]))).encode())\n"
        "        h.update(b'|')\n"
        "    return h.hexdigest()\n"
    )
    old = hashing + (
        "from src.core.items import ItemRegistry\n"
        "pre, pre_backup = dict(ItemRegistry._items), dict(ItemRegistry._backup_items)\n"
        "import src.core.registries\n"
        "post, post_backup = dict(ItemRegistry._items), dict(ItemRegistry._backup_items)\n"
        "from src.core.registries import ResourceRegistry, ItemRegistry as R, EnemyRegistry, RecipeRegistry, RegionRegistry, ServiceRegistry\n"
        "state = [dict(getattr(c, a)) for c, a in ((EnemyRegistry, '_enemies'), (RecipeRegistry, '_recipes'), (ServiceRegistry, '_services'), (RegionRegistry, '_regions'))]\n"
        "print('DIGEST', digest({**post, **pre}, {**post_backup, **pre_backup}, dict(ResourceRegistry._resources), dict(R._items), *state))\n"
    )
    new = hashing + (
        "import sys\n"
        "import tests.conftest as c\n"
        "assert c._SNAPSHOT is None and not any(m == 'src' or m.startswith('src.') for m in sys.modules)\n"
        "import src.engine.kernel\n"
        "s = c._SNAPSHOT\n"
        "assert s is not None\n"
        "print('DIGEST', digest(s.items, s.backup, s.resources, s.registries_items, *[d for _, _, d in s.catalog]))\n"
    )
    old_out, new_out = _child(old), _child(new)
    assert "DIGEST" in old_out.stdout, old_out.stderr[-2000:]
    assert "DIGEST" in new_out.stdout, new_out.stderr[-2000:]
    assert new_out.stdout.split("DIGEST")[1] == old_out.stdout.split("DIGEST")[1]


@pytest.mark.parametrize("first_import", ["src", "src.core.items", "src.engine.kernel"])
def test_the_first_src_import_leaves_one_src_module_with_every_submodule_bound(first_import: str) -> None:
    """The snapshot imports src from inside the import hook; a second `src` module would unbind what it loaded."""
    code = (
        "import sys, importlib\n"
        "import tests.conftest as c\n"
        f"importlib.import_module({first_import!r})\n"
        "assert c._SNAPSHOT is not None\n"
        "names = [m for m in sys.modules if m.startswith('src.')]\n"
        "unbound = [m for m in names if getattr(sys.modules[m.rpartition('.')[0]], m.rpartition('.')[2], None) is not sys.modules[m]]\n"
        "print('RESULT', len(names) > 0, unbound)\n"
    )
    done = _child(code)
    assert "RESULT True []" in done.stdout, done.stdout[-1000:] + done.stderr[-2000:]


def _child_pytest(tmp_path: Path, test_source: str, plugin_source: str = "") -> subprocess.CompletedProcess:
    """Run a generated test file under the root conftest loaded as a plugin, in a child process outside tests/."""
    (tmp_path / "test_generated.py").write_text(test_source, encoding="utf-8")
    (tmp_path / "forcing_plugin.py").write_text(plugin_source or "pass\n", encoding="utf-8")
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "PYTHONPATH": f"{tmp_path}:{REPO}", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "forcing_plugin", "-p", "tests.conftest",
         "--resource-budget", "off", "--rootdir", str(tmp_path), str(tmp_path / "test_generated.py")],
        cwd=tmp_path, capture_output=True, text=True, timeout=600, env=env,
    )


_REAL_RNG = "from src.platform.rng import DeterministicRNG\n    rng = DeterministicRNG(1)"
_MOCK_RNG = "from unittest.mock import MagicMock\n    rng = MagicMock()"


def _body_import_test(name: str, rng: str, redirected: bool, marker: str = "") -> str:
    """A test that imports the kernel in its body, names a run and checks where a default repository would write."""
    return (
        f"{marker}def {name}(tmp_path):\n    from src.engine import kernel\n    from src.observability.reporting.artifact_repository "
        f"import RunArtifactRepository\n    {rng}\n    kernel.new_run_id(rng)\n"
        f"    assert (RunArtifactRepository().base_dir == str(tmp_path / 'data_runs')) is {redirected}\n\n"
    )


@pytest.mark.parametrize(("rng", "redirected"), [(_REAL_RNG, False), (_MOCK_RNG, True)], ids=["real", "mock"])
def test_a_kernel_imported_in_the_test_body_is_redirected_like_any_other(tmp_path: Path, rng: str, redirected: bool) -> None:
    """The redirect is installed late, right after the kernel module runs; the next test in the process gets the normal path."""
    source = _body_import_test("test_first", rng, redirected) + _body_import_test("test_second", _MOCK_RNG, True)
    done = _child_pytest(tmp_path, source)
    assert done.returncode == 0 and "2 passed" in done.stdout, done.stdout[-1500:]
    assert not (tmp_path / "data" / "runs").exists()


def test_an_armed_installer_whose_test_never_imports_src_leaves_nothing_behind(tmp_path: Path) -> None:
    """Each test arms its own installer and removes it at teardown, without importing src."""
    source = (
        "import sys\n\ndef test_no_src():\n    assert 'src' not in sys.modules\n\n"
        "def test_after():\n    armed = [f for f in sys.meta_path if type(f).__name__ == '_AfterFirstKernelImport']\n"
        "    assert len(armed) == 1 and 'src' not in sys.modules  # this test's own, never an earlier one's\n"
    )
    done = _child_pytest(tmp_path, source)
    assert done.returncode == 0 and "2 passed" in done.stdout, done.stdout[-1500:]


def test_real_data_runs_still_opts_out_of_the_late_redirect(tmp_path: Path) -> None:
    """The opt-out marker also covers a kernel imported in the body."""
    source = "import pytest\n\n" + _body_import_test("test_marked", _MOCK_RNG, False, "@pytest.mark.real_data_runs\n")
    done = _child_pytest(tmp_path, source)
    assert done.returncode == 0, done.stdout[-1500:]


def test_a_failed_snapshot_makes_every_later_test_fail_instead_of_running_without_isolation(tmp_path: Path) -> None:
    """B2 of the review: if the snapshot raises, the finder is already gone and later src imports succeed; the guard fails."""
    plugin = (
        "import tests.conftest as c\n"
        "def boom():\n    raise RuntimeError('forced snapshot failure')\n"
        "c._take_src_snapshot = boom\n"
    )
    source = (
        "def test_first_import_sees_the_error():\n"
        "    try:\n        import src.core.items  # noqa: F401\n    except RuntimeError:\n        pass\n\n"
        "def test_second_import_succeeds_but_isolation_is_off():\n    import src.core.items  # noqa: F401\n\n"
        "def test_later_test():\n    assert True\n"
    )
    done = _child_pytest(tmp_path, source, plugin)
    assert done.returncode != 0, done.stdout[-1500:]
    assert "test isolation is off" in done.stdout and "forced snapshot failure" in done.stdout
