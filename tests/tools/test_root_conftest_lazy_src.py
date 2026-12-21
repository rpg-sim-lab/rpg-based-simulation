"""TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT: the root tests/conftest.py imports src only when something imports it.

Both tests run a child process, so this file imports no src itself and runs in the light lane. The registry fixtures'
own behaviour in a src-using run is `tests/unit/test_root_conftest_registry_isolation.py`.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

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
