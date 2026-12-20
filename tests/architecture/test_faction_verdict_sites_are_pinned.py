"""Every faction-verdict decision site is a pinned row, and every row is a site (TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS).

Milestone 1 closes with monster-pair faction hostility disclosed, not met (owner #1093 7836541049). ``tools/test_architecture/faction_verdict_scan.py`` finds the sites with
an AST scan; this test holds the list from growing, the way ``test_no_name_switches_in_decision_paths.py`` does for name switches. The list can only shrink.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import pytest
import yaml

from tools.test_architecture import faction_verdict_scan as scan

pytestmark = pytest.mark.architecture

REPO = Path(__file__).resolve().parents[2]
PINNED = REPO / "tests" / "architecture" / "faction_verdict_sites.yaml"
DISCLOSURE = "#1093 7836541049"
RETIRE_TICKET = "TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS"


def _doc() -> dict:
    return yaml.safe_load(PINNED.read_text(encoding="utf-8")) or {}


def _key(r: dict) -> scan.Row:
    return (r["file"], r["symbol"], r["callee"], r["kind"])


def _pinned() -> Dict[scan.Row, int]:
    return {_key(r): int(r["count"]) for r in _doc().get("rows") or []}


def _excluded() -> List[scan.Row]:
    return [_key(r) for r in _doc().get("excluded") or []]


def _rows(source: str, rel: str = "src/engine/x.py") -> Dict[scan.Row, int]:
    return dict(scan.scan_source(source, rel))


# --------------------------------------------------------------------------------------------- the real tree
def test_every_faction_verdict_site_is_a_pinned_row_and_every_row_is_a_site():
    assert scan.check(scan.scan_tree(REPO), _pinned(), _excluded()) == []


def test_every_row_has_a_reason_that_cites_the_disclosure_and_the_retiring_ticket():
    for r in _doc().get("rows") or []:
        assert DISCLOSURE in r["reason"], r
        assert r["ticket"] == RETIRE_TICKET, r
        assert isinstance(r["pair"], bool), r


def test_every_excluded_entry_has_a_reason():
    for r in _doc().get("excluded") or []:
        assert r["reason"].strip(), r


def test_a_row_is_for_a_callee_the_scan_knows():
    known = {*scan.CALLEES, scan.SAME_FACTION_COMPARE}
    assert {callee for _, _, callee, _ in _pinned()} <= known


def test_a_site_in_a_package_outside_name_switch_scan_is_not_scanned(tmp_path):
    for pkg in ("engine", "api"):
        d = tmp_path / "src" / pkg
        d.mkdir(parents=True)
        (d / "m.py").write_text("from x import relation\n\ndef f(a, b):\n    return relation(a, b)\n", encoding="utf-8")
    assert {k[0] for k in scan.scan_tree(tmp_path)} == {"src/engine/m.py"}


# --------------------------------------------------------------------------------------------- the scan
@pytest.mark.parametrize("callee", scan.CALLEES)
def test_a_direct_call_is_a_row(callee):
    assert _rows(f"from src.engine.hostility import {callee}\n\ndef f(a, b):\n    return {callee}(a, b)\n") == {("src/engine/x.py", "f", callee, "call"): 1}


def test_an_aliased_import_counts_under_the_original_name():
    src = "from src.engine.hostility import relation as rel\n\ndef f(a, b):\n    return rel(a, b)\n"
    assert _rows(src) == {("src/engine/x.py", "f", "relation", "call"): 1}


def test_an_attribute_call_counts_by_the_attribute_name():
    assert _rows("def f(svc, a, b):\n    return svc.are_entities_hostile(a, b)\n") == {("src/engine/x.py", "f", "are_entities_hostile", "call"): 1}


@pytest.mark.parametrize("source", [
    "from x import perceived_hostile\n\ndef f(xs):\n    return list(filter(perceived_hostile, xs))\n",
    "from x import relation\n\ndef f(xs):\n    return sorted(xs, key=relation)\n",
    "from x import relation as rel\n\ndef f(xs):\n    return filter(rel, xs)\n",
    "def f(svc):\n    check = svc.are_entities_hostile\n    return check\n",
    "def f(xs):\n    return [x for x in map(mod.attack_allowed, xs)]\n",
])
def test_a_callee_passed_as_a_function_is_a_ref_row(source):
    rows = _rows(source)
    assert len(rows) == 1
    ((_, symbol, callee, kind), count), = rows.items()
    assert (symbol, kind, count) == ("f", "ref", 1) and callee in scan.CALLEES


def test_a_bare_name_bound_by_the_modules_own_def_counts():
    src = "def relation(a, b):\n    return None\n\ndef f(a, b):\n    return relation(a, b), filter(relation, [a])\n"
    assert _rows(src) == {("src/engine/x.py", "f", "relation", "call"): 1, ("src/engine/x.py", "f", "relation", "ref"): 1}


@pytest.mark.parametrize("source", [
    "def f(xs):\n    relation = xs[0]\n    return use(relation)\n",                          # a local variable
    "def f(relation):\n    return use(relation)\n",                                           # a parameter
    "def f(xs):\n    return [use(relation) for relation in xs]\n",                            # a comprehension target
    "def f(xs):\n    for relation in xs:\n        use(relation)\n",                           # a loop variable
])
def test_a_local_named_like_a_callee_is_not_a_reference(source):
    assert _rows(source) == {}


def test_a_call_is_not_also_counted_as_a_ref():
    assert set(_rows("def f(svc, a, b):\n    return svc.relation(a, b)\n")) == {("src/engine/x.py", "f", "relation", "call")}


@pytest.mark.parametrize("op", ["==", "!=", "is", "is not"])
def test_a_compare_of_two_faction_id_reads_is_a_same_faction_compare_row(op):
    src = f"def f(a, b):\n    return get_faction_id_str(a) {op} get_faction_id_str(b)\n"
    assert _rows(src) == {("src/engine/x.py", "f", scan.SAME_FACTION_COMPARE, "compare"): 1}


def test_a_nested_function_is_reported_through_its_outer_scopes():
    src = "from x import relation\n\nclass C:\n    def m(self, a):\n        def inner(b):\n            return relation(a, b)\n        return inner\n"
    assert set(_rows(src)) == {("src/engine/x.py", "C.m.inner", "relation", "call")}


def test_a_module_level_call_has_the_module_symbol():
    assert set(_rows("from x import relation\nX = relation(1, 2)\n")) == {("src/engine/x.py", "<module>", "relation", "call")}


def test_two_calls_in_one_function_are_one_row_of_count_two():
    assert _rows("from x import relation\n\ndef f(a, b):\n    relation(a, b)\n    return relation(b, a)\n") == {("src/engine/x.py", "f", "relation", "call"): 2}


@pytest.mark.parametrize("source", [
    "def f(a):\n    return get_faction_id_str(a)\n",                                       # an id read that is not compared
    "def f(a):\n    return get_faction_id_str(a) == 'wolves'\n",                           # compared with a constant, not a second read
    "def relation(a, b):\n    return None\n",                                             # a definition is not a call
    "from x import relationship\n\ndef f(a, b):\n    return relationship(a, b) + faction_hostile_count(a)\n",            # a name that only contains a callee name
    "from x import relation\n",                                                            # an import is not a read
])
def test_negative_shapes_make_no_row(source):
    assert _rows(source) == {}


# --------------------------------------------------------------------------------------------- the ratchet
def test_a_new_call_in_a_gating_module_fails_as_a_new_faction_verdict_decision(tmp_path):
    d = tmp_path / "src" / "engine"
    d.mkdir(parents=True)
    (d / "fresh.py").write_text("from x import are_entities_hostile\n\ndef pick(a, b):\n    return are_entities_hostile(a, b)\n", encoding="utf-8")
    problems = scan.check(scan.scan_tree(tmp_path), _pinned(), _excluded())
    assert any("new faction-verdict decision src/engine/fresh.py/pick/are_entities_hostile/call" in p for p in problems)


ROW: scan.Row = ("src/engine/x.py", "f", "relation", "call")


def test_a_higher_count_fails():
    assert any("new faction-verdict decision" in p for p in scan.check({ROW: 2}, {ROW: 1}, []))


def test_a_gone_site_fails_with_the_remove_instruction():
    assert any("remove or lower the row in the same change" in p for p in scan.check({}, {ROW: 1}, []))


def test_a_lower_count_fails():
    assert any("remove or lower the row" in p for p in scan.check({ROW: 1}, {ROW: 2}, []))


def test_an_equal_list_passes():
    assert scan.check({ROW: 1}, {ROW: 1}, []) == []


def test_an_excluded_site_is_not_a_violation_and_a_stale_entry_is():
    assert scan.check({ROW: 1}, {}, [ROW]) == []
    assert any("stale excluded entry" in p for p in scan.check({}, {}, [ROW]))


def test_rows_render_as_yaml_the_pinned_file_can_hold():
    assert yaml.safe_load(scan.render_rows({ROW: 3}))["rows"] == [{"file": ROW[0], "symbol": "f", "callee": "relation", "kind": "call", "count": 3}]
