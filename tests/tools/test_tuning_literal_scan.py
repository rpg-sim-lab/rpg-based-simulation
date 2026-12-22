"""Unit cases for tools/test_architecture/tuning_literal_scan.py."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.test_architecture import name_switch_scan
from tools.test_architecture import tuning_literal_scan as scan

LEDGER = frozenset({"COMB-001"})


def _found(source: str) -> list:
    return [(x.symbol, x.value, x.shape) for x in scan.scan_source(source, "src/ai/mod.py")]


@pytest.mark.parametrize(
    "source, expected",
    [
        ("RATE = 0.3\n", [("RATE", 0.3, "constant")]),
        ("_LIMIT: int = 40\n", [("_LIMIT", 40, "constant")]),
        ("FLOOR = -3\n", [("FLOOR", -3, "constant")]),
        ("A = B = 7\n", [("A", 7, "constant"), ("B", 7, "constant")]),
        ("WEIGHT = 1.0\n", [("WEIGHT", 1.0, "constant")]),
        ("class C:\n    COST = 8.0\n", [("C.COST", 8.0, "constant")]),
        ("class P(IntEnum):\n    THRESHOLD = 0.6\n", [("P.THRESHOLD", 0.6, "constant")]),
        ("if X:\n    RATE = 4\n", [("RATE", 4, "constant")]),
    ],
)
def test_a_constant_is_found(source, expected):
    assert _found(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        "rate = 0.3\n",
        "def f():\n    RATE = 0.3\n",
        "FLAG = True\n",
        "NAME = 'x'\n",
        "RATE = load(3)\n",
        "class K(IntEnum):\n    HERO = 3\n",
        "class K(enum.IntFlag):\n    HERO = 8\n",
        "class K(str, Enum):\n    HERO = 3\n",
        "class C:\n    cost: float = 8.0\n",
    ],
)
def test_a_constant_is_not_found(source):
    assert _found(source) == []


@pytest.mark.parametrize(
    "source, values",
    [
        ("def f(a):\n    return a > 20\n", [20]),
        ("def f(a):\n    return 0.9 <= a\n", [0.9]),
        ("def f(a):\n    return 3 < a < 9\n", [3, 9]),
        ("def f(a):\n    return a in (4, 5)\n", [4, 5]),
        ("def f(a):\n    return a < -40\n", [-40]),
    ],
)
def test_a_compare_literal_is_found(source, values):
    assert _found(source) == [("f", v, "compare") for v in values]


@pytest.mark.parametrize("literal", ["0", "1", "-1", "2", "0.5", "1.0", "100", "100.0", "True"])
def test_an_exempt_compare_literal_is_not_found(literal):
    assert _found(f"def f(a):\n    return a > {literal}\n") == []


def test_arithmetic_call_and_default_literals_are_not_found():
    assert _found("def f(a, b=7):\n    return max(0.3, a * 0.4) + b\n") == []


def test_symbols_are_qualified_names_and_module_level_compares():
    source = "if X > 9:\n    pass\nclass C:\n    def m(self):\n        def inner(a):\n            return a > 9\n"
    assert [symbol for symbol, _, _ in _found(source)] == ["<module>", "C.m.inner"]


def test_the_package_list_is_the_name_switch_one():
    assert scan.SCAN is name_switch_scan.SCAN


def _tree(root: Path, files: dict) -> Path:
    for rel, body in files.items():
        target = root / "src" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    return root


def test_only_gating_packages_are_read(tmp_path):
    root = _tree(tmp_path, {"ai/a.py": "RATE = 3\n", "api/a.py": "RATE = 3\n", "top.py": "RATE = 3\n"})
    assert [x.file for x in scan.scan_tree(root)] == ["src/ai/a.py"]


# ------------------------------------------------------------------------------------------------------------------------------ the ratchet
def _literals(source: str) -> list:
    return scan.scan_source(source, "src/ai/mod.py")


def _row(symbol: str, value, count: int = 1, ruling: str = "unruled", **extra) -> dict:
    return {"file": "src/ai/mod.py", "symbol": symbol, "value": value, "count": count, "class": ruling, **extra}


def _base(symbol: str, value, count: int = 1) -> dict:
    return {("src/ai/mod.py", symbol, value): count}


def _from(symbol: str) -> dict:
    return {"file": "src/ai/mod.py", "symbol": symbol}


def _check(source: str, rows: list, baseline: dict) -> str:
    return "\n".join(scan.check(_literals(source), rows, baseline, LEDGER))


def _fn(name: str, *values) -> str:
    return f"def {name}(a):\n" + "".join(f"    x = a > {v}\n" for v in values)


def test_a_matching_allowlist_passes():
    assert _check(_fn("f", 9, 9), [_row("f", 9, 2)], _base("f", 9, 2)) == ""


def test_a_new_literal_fails_and_the_message_never_offers_unruled():
    text = _check(_fn("f", 9), [], {})
    assert "new tuning literal" in text and "rpg-planner" in text and "renamed_from" in text and "unruled" not in text


def test_a_stale_and_an_over_counted_row_fail():
    assert "stale row" in _check("", [_row("f", 9)], _base("f", 9))
    assert "stale row" in _check(_fn("f", 9), [_row("f", 9, 2)], _base("f", 9, 2))


def test_more_literals_than_the_row_counts_fail():
    assert "2 found, 1 allowed" in _check(_fn("f", 9, 9), [_row("f", 9)], _base("f", 9))


def test_an_unruled_row_outside_the_baseline_fails():
    assert "baseline does not hold" in _check(_fn("f", 9), [_row("f", 9)], {})


def test_an_unruled_count_above_the_baseline_fails():
    assert "baseline does not hold" in _check(_fn("f", 9, 9), [_row("f", 9, 2)], _base("f", 9))


def test_a_renamed_symbol_passes():
    assert _check(_fn("g", 9), [_row("g", 9, renamed_from=_from("f"))], _base("f", 9)) == ""


def test_a_function_split_in_two_passes():
    rows = [_row("g", 9, renamed_from=_from("f")), _row("h", 9, renamed_from=_from("f"))]
    assert _check(_fn("g", 9) + _fn("h", 9), rows, _base("f", 9, 2)) == ""


def test_one_site_moved_out_of_two_passes():
    rows = [_row("f", 9), _row("g", 9, renamed_from=_from("f"))]
    assert _check(_fn("f", 9) + _fn("g", 9), rows, _base("f", 9, 2)) == ""


def test_a_site_moved_into_a_symbol_that_already_had_the_value_passes():
    rows = [_row("g", 9, 2, renamed_from=_from("f"))]
    assert _check(_fn("g", 9, 9), rows, {**_base("g", 9), **_base("f", 9)}) == ""


@pytest.mark.parametrize(
    "source, rows",
    [
        (_fn("f", 9) + _fn("g", 9), [_row("f", 9), _row("g", 9, renamed_from=_from("f"))]),
        (_fn("g", 9) + _fn("h", 9), [_row("g", 9, renamed_from=_from("f")), _row("h", 9, renamed_from=_from("f"))]),
    ],
    ids=["old-key-still-there", "claimed-twice"],
)
def test_claiming_more_than_the_baseline_holds_fails(source, rows):
    assert "The extra one is new" in _check(source, rows, _base("f", 9))


def test_renamed_from_a_key_the_baseline_does_not_hold_with_that_value_fails():
    assert "not in the baseline" in _check(_fn("g", 8), [_row("g", 8, renamed_from=_from("f"))], _base("f", 9))


@pytest.mark.parametrize(
    "ruling, extra, expected",
    [
        ("law", {"ledger_id": "COMB-001"}, ""),
        ("law", {"bible": "02 combat laws, 1.1"}, ""),
        ("law", {"ledger_id": "NOPE-9"}, "not an entry id"),
        ("law", {"ledger_id": "NOPE-9", "bible": "02, 1.1"}, "not an entry id"),
        ("law", {}, "needs ledger_id"),
        ("move", {"ticket": "TCK-20990101-X"}, ""),
        ("move", {}, "move-to-data ticket"),
        ("not_tuning", {"reason": "index"}, ""),
        ("not_tuning", {}, "needs a reason"),
        ("guess", {}, "is not one of"),
    ],
)
def test_each_class_requires_its_field(ruling, extra, expected):
    text = _check(_fn("f", 9), [_row("f", 9, ruling=ruling, **extra)], {})
    assert (expected in text) if expected else text == ""


def test_a_duplicate_key_and_a_bad_count_fail():
    assert "2 rows for one key" in _check(_fn("f", 9), [_row("f", 9), _row("f", 9)], _base("f", 9))
    assert "positive integer" in _check(_fn("f", 9), [_row("f", 9, 0)], _base("f", 9))


def test_a_bible_only_law_row_is_counted_as_a_gap():
    rows = [_row("f", 9, ruling="law", bible="02, 1.1"), _row("g", 9, ruling="law", ledger_id="COMB-001")]
    assert "law 2" in scan.summary(rows) and scan.summary(rows).endswith("(gaps): 1")


# ------------------------------------------------------------------------------------------------------------------------------ files and CLI
def test_write_baseline_round_trips_and_refuses_a_ruled_row(tmp_path, capsys):
    root = _tree(tmp_path, {"ai/a.py": "RATE = 0.000001\nBIG = 3456000\nLOW = -2.5\n"})
    assert scan.main(["--write-baseline", "a" * 40], root=root) == 0
    assert scan.digest(root / scan.BASELINE) in capsys.readouterr().out
    sha, baseline = scan.load_baseline(root / scan.BASELINE)
    assert sha == "a" * 40
    assert scan.check(scan.scan_tree(root), scan.load_rows(root / scan.ALLOWLIST), baseline, LEDGER) == []
    allowlist = root / scan.ALLOWLIST
    allowlist.write_text(allowlist.read_text(encoding="utf-8").replace("class: unruled", "class: move", 1), encoding="utf-8")
    ruled = allowlist.read_bytes()
    assert scan.main(["--write-baseline", "b" * 40], root=root) == 1
    assert allowlist.read_bytes() == ruled
    assert "already ruled" in capsys.readouterr().err


def test_the_cli_prints_text_and_json(tmp_path, capsys):
    root = _tree(tmp_path, {"ai/a.py": "RATE = 3\n"})
    assert scan.main([], root=root) == 0
    assert "src/ai/a.py:1\tRATE\t3\tconstant" in capsys.readouterr().out
    assert scan.main(["--json"], root=root) == 0
    assert json.loads(capsys.readouterr().out)["rows"] == 1
