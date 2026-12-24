"""Tests for the move-aware code-health ratchet (TCK-20261112-CODE-HEALTH-NAMES-AND-REKEYS-MOVED-ROWS), and for renamed
symbols and partial row sets (TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS).

`likely_moves` and `move_rows` are tested on hand-built findings and rows; the CLI tests run in the scratch repository
of `conftest.py` and move one complexipy function between two sample files. Nothing here touches the real registry.
"""
from __future__ import annotations

import itertools
import json
from dataclasses import replace
from pathlib import Path

import pytest

from codebase.health import registry
from codebase.health.findings import TOOL_AST_GREP, TOOL_JSCPD
from codebase.health.ratchet import compare, format_report, format_summary, likely_moves
from codebase.health.registry import MoveRefusedError, MoveRequest, move_rows
from tests.codebase.conftest import _f, _rows, _run, _scan_arg

SYMBOL = "risky"


def _cx(file: str, symbol: str | None, value: int, rule: str = "cognitive-complexity", tool: str = "complexipy"):
    return _f(file, rule, value, symbol=symbol, tool=tool)


def _move(rows, findings, old_file, new_file, symbol=None, new_symbol=None):
    return move_rows(rows, findings, MoveRequest(old_file, new_file, symbol, new_symbol))


def _moves(old: list, new: list, rows_of=None):
    return likely_moves(compare(new, _rows(rows_of if rows_of is not None else old)))


# ── likely_moves: the pairing rule ────────────────────────────────────────────


def test_a_gone_row_and_a_new_finding_with_the_same_symbol_tool_and_rule_are_one_pair():
    moves = _moves([_cx("a.py", "f", 20)], [_cx("b.py", "f", 20)])
    assert [(m.row.file, m.finding.file, m.ambiguous) for m in moves] == [("a.py", "b.py", False)]
    assert moves[0].command == "python3 -m codebase.health move a.py b.py --symbol f"


def test_a_value_over_the_ceiling_is_not_a_move():
    assert _moves([_cx("a.py", "f", 20)], [_cx("b.py", "f", 21)]) == ()


def test_a_value_under_the_ceiling_is_still_a_move():
    assert len(_moves([_cx("a.py", "f", 20)], [_cx("b.py", "f", 12)])) == 1


@pytest.mark.parametrize(
    ("symbol", "tool"),
    [(None, "ruff"), ("<module>", TOOL_AST_GREP), ("dup:other.py", TOOL_JSCPD)],
    ids=["file-level", "module", "jscpd-pair"],
)
def test_file_level_module_and_jscpd_rows_are_never_paired(symbol, tool):
    old = [_cx("a.py", symbol, 5, rule="R", tool=tool)]
    new = [_cx("b.py", symbol, 5, rule="R", tool=tool)]
    assert _moves(old, new) == ()


def test_the_same_file_is_not_a_move():
    assert likely_moves(compare([_cx("a.py", "f", 20, rule="other")], _rows([_cx("a.py", "f", 20)]))) == ()


def test_a_different_rule_or_tool_is_not_a_move():
    assert _moves([_cx("a.py", "f", 20)], [_cx("b.py", "f", 20, rule="function-length", tool="line_count")]) == ()


def test_two_candidate_files_for_one_row_list_both_as_ambiguous():
    moves = _moves([_cx("a.py", "f", 20)], [_cx("b.py", "f", 20), _cx("c.py", "f", 20)])
    assert [(m.finding.file, m.ambiguous) for m in moves] == [("b.py", True), ("c.py", True)]


def test_two_gone_rows_for_one_finding_list_both_as_ambiguous():
    moves = _moves([_cx("a.py", "run", 20), _cx("b.py", "run", 20)], [_cx("c.py", "run", 20)])
    assert [(m.row.file, m.ambiguous) for m in moves] == [("a.py", True), ("b.py", True)]


def test_the_order_is_old_file_then_symbol_then_new_file_whatever_the_input_order():
    old = [_cx("b.py", "g", 9), _cx("a.py", "h", 9), _cx("a.py", "f", 9)]
    new = [_cx("z.py", "g", 9), _cx("y.py", "h", 9), _cx("x.py", "f", 9)]
    first = [(m.row.file, m.row.symbol) for m in _moves(old, new)]
    assert first == [("a.py", "f"), ("a.py", "h"), ("b.py", "g")]
    assert [(m.row.file, m.row.symbol) for m in _moves(old[::-1], new[::-1])] == first


def test_pairing_never_changes_the_ratchet_result():
    result = compare([_cx("b.py", "f", 20)], _rows([_cx("a.py", "f", 20)]))
    likely_moves(result)
    assert result.blocking_failed and len(result.new) == 1 and len(result.gone) == 1 and not result.worse


def test_the_report_and_the_summary_name_the_pair_and_the_command():
    result = compare([_cx("b.py", "f", 20)], _rows([_cx("a.py", "f", 20)]))
    moves = likely_moves(result)
    command = "python3 -m codebase.health move a.py b.py --symbol f"
    report = format_report(result, moves=moves)
    assert "likely move" in report and command in report and report.count("FAIL") == 1
    summary = format_summary(result, moves=moves)
    assert "likely move" in summary and command in summary
    assert "likely move" not in format_report(result) and "likely move" not in format_summary(result)


def test_an_ambiguous_pair_is_tagged_in_the_report():
    result = compare([_cx("b.py", "f", 20), _cx("c.py", "f", 20)], _rows([_cx("a.py", "f", 20)]))
    assert format_report(result, moves=likely_moves(result)).count("ambiguous") == 2


# ── move_rows ─────────────────────────────────────────────────────────────────


def test_move_rows_changes_file_and_nothing_else():
    rows = _rows([_cx("a.py", "f", 20), _cx("a.py", "keep", 7), _cx("c.py", "g", 3)])
    findings = [_cx("b.py", "f", 18), _cx("a.py", "keep", 7), _cx("c.py", "g", 3)]
    moved, changes, _ = _move(rows, findings, "a.py", "b.py")
    original = next(r for r in rows if r.symbol == "f")
    assert replace(next(r for r in moved if r.file == "b.py"), file="a.py") == original
    assert {(r.file, r.symbol) for r in moved} == {("b.py", "f"), ("a.py", "keep"), ("c.py", "g")}
    assert len(changes) == 1 and "ceiling 20 kept" in changes[0]


def test_move_rows_with_a_symbol_moves_only_that_symbol():
    rows = _rows([_cx("a.py", "f", 20), _cx("a.py", "g", 20)])
    findings = [_cx("b.py", "f", 20), _cx("b.py", "g", 20)]
    moved, _, _ = _move(rows, findings, "a.py", "b.py", symbol="f")
    assert {(r.file, r.symbol) for r in moved} == {("b.py", "f"), ("a.py", "g")}


def test_move_rows_leaves_rows_whose_code_did_not_move_where_they_are():
    rows = _rows([_cx("a.py", "f", 20), _cx("a.py", "stays", 20)])
    findings = [_cx("b.py", "f", 20), _cx("a.py", "stays", 20)]
    moved, _, left = _move(rows, findings, "a.py", "b.py")
    assert {(r.file, r.symbol) for r in moved} == {("b.py", "f"), ("a.py", "stays")}
    assert len(left) == 1 and "stays" in left[0] and "still found at old key" in left[0]


def _refused(rows, findings, symbol=None, new_file="b.py", new_symbol=None) -> str:
    before = list(rows)
    with pytest.raises(MoveRefusedError) as caught:
        _move(rows, findings, "a.py", new_file, symbol, new_symbol)
    assert rows == before
    return caught.value.reason


def test_move_rows_refuses_a_value_over_the_ceiling():
    assert "above its ceiling" in _refused(_rows([_cx("a.py", "f", 20)]), [_cx("b.py", "f", 21)])


def test_move_rows_refuses_when_the_target_already_has_the_row():
    rows = _rows([_cx("a.py", "f", 20), _cx("b.py", "f", 20)])
    assert "already has a row" in _refused(rows, [_cx("b.py", "f", 20)])


def test_move_rows_refuses_a_symbol_that_did_not_move():
    rows = _rows([_cx("a.py", "f", 20)])
    assert "cannot be moved" in _refused(rows, [_cx("a.py", "f", 20), _cx("b.py", "f", 20)], symbol="f")
    assert "cannot be moved" in _refused(rows, [], symbol="f")


def test_move_rows_with_a_symbol_refuses_if_one_of_its_rows_did_not_move():
    rows = _rows([_cx("a.py", "f", 20), _cx("a.py", "f", 30, rule="function-length", tool="line_count")])
    findings = [_cx("b.py", "f", 20)]
    assert "cannot be moved" in _refused(rows, findings, symbol="f")


def test_move_rows_refuses_when_nothing_would_move_or_the_files_are_the_same():
    rows = _rows([_cx("a.py", "f", 20)])
    assert "no row" in _refused(rows, [_cx("a.py", "f", 20)])
    assert "same file" in _refused(rows, [_cx("a.py", "f", 20)], new_file="a.py")


def test_move_rows_does_not_move_file_level_or_module_rows():
    rows = _rows([_f("a.py", "F401", 2), _cx("a.py", "<module>", 1, rule="e3", tool=TOOL_AST_GREP)])
    findings = [_f("b.py", "F401", 2), _cx("b.py", "<module>", 1, rule="e3", tool=TOOL_AST_GREP)]
    assert "no row" in _refused(rows, findings)


# ── The command, end to end in a scratch repository ───────────────────────────


def _move_risky(repo: Path, new_file: str = "sample_src/moved.py") -> None:
    """The sample's `risky` complexipy function (and its function-length row, if any) now lives in `new_file`."""
    for name, file_key in (("complexipy.json", "path"), ("line_count.json", "file")):
        path = repo / "scan" / name
        data = json.loads(path.read_text())
        entries = data if isinstance(data, list) else data.get("entries", data.get("results", []))
        for entry in entries:
            if isinstance(entry, dict) and SYMBOL in str(entry.get("function_name", entry.get("symbol", ""))):
                entry[file_key] = new_file
        path.write_text(json.dumps(data))


def _registry_bytes(repo: Path) -> bytes:
    return (repo / "reg.jsonl").read_bytes()


def test_check_fails_a_moved_function_and_names_the_pair_then_move_makes_it_pass(seeded, capsys):
    _move_risky(seeded)
    capsys.readouterr()
    assert _run(seeded, "check", *_scan_arg(seeded)) == 1
    out = capsys.readouterr().out
    assert "likely move" in out and f"move sample_src/bad.py sample_src/moved.py --symbol {SYMBOL}" in out

    before = _registry_bytes(seeded).splitlines()
    assert _run(seeded, "move", "sample_src/bad.py", "sample_src/moved.py", "--symbol", SYMBOL, *_scan_arg(seeded)) == 0
    after = _registry_bytes(seeded).splitlines()
    gone = [json.loads(x) for x in before if x not in after]
    added = [json.loads(x) for x in after if x not in before]
    assert gone and len(gone) == len(added)
    assert all({**g, "file": "sample_src/moved.py"} in added for g in gone)
    assert _run(seeded, "check", *_scan_arg(seeded)) == 0
    assert "likely move" not in capsys.readouterr().out


def test_the_summary_file_lists_the_pair(seeded):
    _move_risky(seeded)
    summary = seeded / "summary.md"
    assert _run(seeded, "check", *_scan_arg(seeded), "--summary-out", str(summary)) == 1
    assert "likely move" in summary.read_text() and "sample_src/moved.py" in summary.read_text()


def test_a_refused_move_exits_2_and_leaves_the_registry_byte_identical(seeded, capsys):
    _move_risky(seeded)
    before = _registry_bytes(seeded)
    assert _run(seeded, "move", "sample_src/bad.py", "sample_src/moved.py", "--symbol", "nosuch", *_scan_arg(seeded)) == 2
    assert _run(seeded, "move", "sample_src/dup_a.py", "sample_src/moved.py", *_scan_arg(seeded)) == 2
    assert _run(seeded, "move", "sample_src/bad.py", "sample_src/bad.py", *_scan_arg(seeded)) == 2
    assert "refusing" in capsys.readouterr().err
    assert _registry_bytes(seeded) == before


def test_move_refuses_a_value_over_the_ceiling_and_writes_nothing(seeded):
    _move_risky(seeded)
    path = seeded / "scan" / "complexipy.json"
    data = json.loads(path.read_text())
    for entry in data:
        if entry["function_name"] == SYMBOL:
            entry["complexity"] += 5
    path.write_text(json.dumps(data))
    before = _registry_bytes(seeded)
    assert _run(seeded, "move", "sample_src/bad.py", "sample_src/moved.py", "--symbol", SYMBOL, *_scan_arg(seeded)) == 2
    assert _registry_bytes(seeded) == before
    assert registry.load_rows(seeded / "reg.jsonl", seeded, check_files=False)


# ── Renamed symbols: likely_moves proposes "rename?" pairs ────────────────────


def test_a_dropped_class_prefix_is_a_rename_pair_with_an_as_command():
    moves = _moves([_cx("a.py", "Intel.infer_blockers", 20)], [_cx("b.py", "infer_blockers", 20)])
    assert [(m.finding.symbol, m.rename, m.ambiguous) for m in moves] == [("infer_blockers", True, False)]
    assert moves[0].command == "python3 -m codebase.health move a.py b.py --symbol Intel.infer_blockers --as infer_blockers"


@pytest.mark.parametrize(
    ("old", "new", "paired"),
    [
        ("C.f", "C.g", True),   # last dotted component renamed under the same class
        ("C.f", "f", True),     # class prefix dropped
        ("f", "C.f", True),     # class prefix added
        ("C.f", "D.f", True),   # class prefix changed
        ("f", "g", False),      # two bare names share nothing
        ("C.f", "D.g", False),  # both parts changed
        ("C.f", "C.f.g", False),  # a nested def is not a rename
    ],
)
def test_the_two_rename_shapes_and_nothing_else_are_paired(old, new, paired):
    assert len(_moves([_cx("a.py", old, 20)], [_cx("b.py", new, 20)])) == int(paired)


def test_a_rename_in_place_is_paired_in_the_same_file():
    moves = _moves([_cx("a.py", "C.old_name", 20)], [_cx("a.py", "C.new_name", 20)])
    assert moves[0].command == "python3 -m codebase.health move a.py a.py --symbol C.old_name --as C.new_name"


def test_a_rename_over_the_ceiling_or_across_rules_is_not_paired():
    assert _moves([_cx("a.py", "C.f", 20)], [_cx("b.py", "f", 21)]) == ()
    assert _moves([_cx("a.py", "C.f", 20)], [_cx("b.py", "f", 20, rule="function-length", tool="line_count")]) == ()


def test_a_rename_candidate_beside_a_plain_move_makes_both_ambiguous():
    moves = _moves([_cx("a.py", "C.f", 20)], [_cx("b.py", "C.f", 20), _cx("b.py", "f", 20)])
    assert [(m.finding.symbol, m.rename, m.ambiguous) for m in moves] == [("C.f", False, True), ("f", True, True)]


def test_the_report_and_summary_mark_a_rename_pair():
    result = compare([_cx("b.py", "f", 20)], _rows([_cx("a.py", "C.f", 20)]))
    moves = likely_moves(result)
    assert "C.f -> f (rename?)" in format_report(result, moves=moves)
    assert "C.f -> f (rename?)" in format_summary(result, moves=moves) and "--as f" in format_summary(result, moves=moves)


# ── Renamed symbols: move --symbol S --as NEW_S ───────────────────────────────


def _reviewed(row):
    return replace(row, reviewed=True, retiring_ticket="TCK-20990101-X", added_date="2026-01-02")


def test_as_rekeys_a_renamed_symbol_changing_only_file_and_symbol():
    rows = [_reviewed(r) for r in _rows([_cx("a.py", "Intel.infer", 20), _cx("a.py", "Intel.infer", 40, "function-length", "line_count")])]
    rows += _rows([_cx("a.py", "keep", 7)])
    findings = [_cx("b.py", "infer", 18), _cx("b.py", "infer", 40, "function-length", "line_count"), _cx("a.py", "keep", 7)]
    moved, changes, left = _move(rows, findings, "a.py", "b.py", "Intel.infer", "infer")
    renamed = [r for r in moved if r.symbol == "infer"]
    assert len(renamed) == 2 and all(r.file == "b.py" for r in renamed)
    originals = {(r.tool, r.rule): r for r in rows if r.symbol == "Intel.infer"}
    assert all(replace(r, file="a.py", symbol="Intel.infer") == originals[(r.tool, r.rule)] for r in renamed)
    assert ("a.py", "keep") in {(r.file, r.symbol) for r in moved} and left == []
    assert len(changes) == 2 and all(" as infer " in c for c in changes)


def test_as_renames_in_place_when_new_file_is_old_file():
    rows = _rows([_cx("a.py", "C.old", 20)])
    moved, _, _ = _move(rows, [_cx("a.py", "C.new", 20)], "a.py", "a.py", "C.old", "C.new")
    assert [(r.file, r.symbol, r.ceiling) for r in moved] == [("a.py", "C.new", 20)]


def test_as_refuses_a_name_with_no_finding_in_new_file():
    rows = _rows([_cx("a.py", "C.f", 20)])
    reason = _refused(rows, [_cx("b.py", "f", 20)], symbol="C.f", new_symbol="g")
    assert "cannot be moved" in reason and "no finding at new key" in reason and "for g" in reason


def test_as_refuses_without_symbol_and_when_nothing_changes():
    rows = _rows([_cx("a.py", "f", 20)])
    assert "needs --symbol" in _refused(rows, [_cx("b.py", "g", 20)], new_symbol="g")
    assert "same file" in _refused(rows, [_cx("a.py", "f", 20)], symbol="f", new_file="a.py", new_symbol="f")


def test_as_refuses_when_the_old_key_is_still_found_or_the_new_key_has_a_row():
    rows = _rows([_cx("a.py", "C.f", 20)])
    assert "still found at old key" in _refused(rows, [_cx("a.py", "C.f", 20), _cx("b.py", "f", 20)], "C.f", new_symbol="f")
    rows_with_target = _rows([_cx("a.py", "C.f", 20), _cx("b.py", "f", 20)])
    assert "already has a row" in _refused(rows_with_target, [_cx("b.py", "f", 20)], "C.f", new_symbol="f")


def test_as_refuses_a_renamed_value_over_the_ceiling():
    assert "above its ceiling" in _refused(_rows([_cx("a.py", "C.f", 20)]), [_cx("b.py", "f", 21)], "C.f", new_symbol="f")


# ── Partial row sets without --symbol ─────────────────────────────────────────


def test_a_partial_move_rekeys_the_moved_rows_and_lists_each_left_row_with_its_reason():
    rows = _rows([_cx("a.py", "f", 20), _cx("a.py", "g", 20), _cx("a.py", "stays", 9), _cx("a.py", "gone", 9)])
    findings = [_cx("b.py", "f", 20), _cx("b.py", "g", 19), _cx("a.py", "stays", 9)]
    moved, changes, left = _move(rows, findings, "a.py", "b.py")
    assert {(r.file, r.symbol) for r in moved} == {("b.py", "f"), ("b.py", "g"), ("a.py", "stays"), ("a.py", "gone")}
    assert len(changes) == 2
    assert sorted(left) == [
        "left gone [complexipy cognitive-complexity] in a.py: no finding at new key (b.py has no [complexipy cognitive-complexity] finding for gone)",
        "left stays [complexipy cognitive-complexity] in a.py: still found at old key (a.py has a [complexipy cognitive-complexity] finding for it)",
    ]


# ── Refusal matrix: no value or ceiling ever goes up ──────────────────────────

_OLD_FOUND = (False, True)
_NEW_VALUE = (None, 15, 20, 21)  # no finding at the new key, under, at, and over the ceiling of 20
_TARGET_ROW = (False, True)
_MODES = (  # (new_file, symbol, new_symbol)
    ("b.py", None, None),
    ("b.py", "C.f", None),
    ("b.py", "C.f", "f"),
    ("a.py", "C.f", "C.g"),
    ("a.py", None, None),
    ("b.py", None, "f"),
)


def _row_payload(row):
    """Everything but the key's file and symbol: what a move must never change."""
    return (row.tool, row.rule, row.value, row.ceiling, row.added_date, row.reviewed, row.retiring_ticket)


@pytest.mark.parametrize(("old_found", "new_value", "target_row", "mode"), list(itertools.product(_OLD_FOUND, _NEW_VALUE, _TARGET_ROW, _MODES)))
def test_no_move_ever_raises_a_value_or_ceiling_or_changes_anything_but_the_key(old_found, new_value, target_row, mode):
    new_file, symbol, new_symbol = mode
    target_symbol = new_symbol or "C.f"
    rows = [_reviewed(r) for r in _rows([_cx("a.py", "C.f", 20), _cx("a.py", "other", 5)])]
    if target_row:
        rows += _rows([_cx(new_file, target_symbol, 3)])
    findings = [_cx("a.py", "other", 5)] + ([_cx("a.py", "C.f", 20)] if old_found else [])
    if new_value is not None:
        findings.append(_cx(new_file, target_symbol, new_value))
    before = list(rows)
    try:
        moved, changes, _ = _move(rows, findings, "a.py", new_file, symbol, new_symbol)
    except MoveRefusedError:
        assert rows == before
        return
    assert sorted(map(_row_payload, moved)) == sorted(map(_row_payload, before))
    current = {f.key: f.value for f in findings}
    assert all(current.get(r.key, r.ceiling) <= r.ceiling for r in moved if (r.file, r.symbol) != ("a.py", "other"))
    assert changes and not old_found and new_value is not None and new_value <= 20 and not target_row


def test_the_matrix_has_moves_as_well_as_refusals():
    """Guard against a vacuous property test: some cases of the matrix move rows."""
    outcomes = []
    for old_found, new_value, target_row, mode in itertools.product(_OLD_FOUND, _NEW_VALUE, _TARGET_ROW, _MODES):
        new_file, symbol, new_symbol = mode
        rows = _rows([_cx("a.py", "C.f", 20)]) + (_rows([_cx(new_file, new_symbol or "C.f", 3)]) if target_row else [])
        findings = ([_cx("a.py", "C.f", 20)] if old_found else []) + (
            [_cx(new_file, new_symbol or "C.f", new_value)] if new_value is not None else [])
        try:
            _move(rows, findings, "a.py", new_file, symbol, new_symbol)
            outcomes.append(True)
        except MoveRefusedError:
            outcomes.append(False)
    assert sum(outcomes) == 8 and outcomes.count(False) == len(outcomes) - 8


# ── --as and partial sets, end to end in a scratch repository ─────────────────


def _relocate(repo: Path, old: tuple[str, str], new: tuple[str, str]) -> None:
    """The definition `old` = (file, qualified name) is now `new` in the staged complexipy and line_count output."""
    path = repo / "scan" / "complexipy.json"
    data = json.loads(path.read_text())
    for entry in data:
        if (entry["path"], entry["function_name"].replace("::", ".")) == old:
            entry["path"], entry["function_name"] = new[0], new[1].replace(".", "::")
    path.write_text(json.dumps(data))
    path = repo / "scan" / "line_count.json"
    data = json.loads(path.read_text())
    for entry in data["records"]:
        if (entry["path"], entry["symbol"]) == old:
            entry["path"], entry["symbol"] = new
    path.write_text(json.dumps(data))


def test_check_proposes_a_rename_and_move_as_makes_it_pass(seeded, capsys):
    _relocate(seeded, ("sample_src/bad.py", SYMBOL), ("sample_src/moved.py", "Holder.risky"))
    capsys.readouterr()
    assert _run(seeded, "check", *_scan_arg(seeded)) == 1
    out = capsys.readouterr().out
    assert "risky -> Holder.risky (rename?)" in out
    assert f"move sample_src/bad.py sample_src/moved.py --symbol {SYMBOL} --as Holder.risky" in out

    before = _registry_bytes(seeded).splitlines()
    assert _run(seeded, "move", "sample_src/bad.py", "sample_src/moved.py", "--symbol", SYMBOL, "--as", "Holder.risky",
                *_scan_arg(seeded)) == 0
    after = _registry_bytes(seeded).splitlines()
    gone = [json.loads(x) for x in before if x not in after]
    added = [json.loads(x) for x in after if x not in before]
    assert gone and len(gone) == len(added)
    assert all({**g, "file": "sample_src/moved.py", "symbol": "Holder.risky"} in added for g in gone)
    assert _run(seeded, "check", *_scan_arg(seeded)) == 0


def test_move_without_symbol_on_a_partially_moved_file_exits_0_and_lists_what_it_left(repo, capsys):
    path = repo / "scan" / "complexipy.json"
    data = json.loads(path.read_text())
    data.append({"complexity": 20, "file_name": "bad.py", "function_name": "helper", "path": "sample_src/bad.py", "refactor_plans": []})
    path.write_text(json.dumps(data))
    assert _run(repo, "seed", *_scan_arg(repo)) == 0
    _relocate(repo, ("sample_src/bad.py", SYMBOL), ("sample_src/moved.py", SYMBOL))
    capsys.readouterr()
    assert _run(repo, "move", "sample_src/bad.py", "sample_src/moved.py", *_scan_arg(repo)) == 0
    out = capsys.readouterr().out
    assert "left helper [complexipy cognitive-complexity] in sample_src/bad.py: still found at old key" in out
    assert "moved 1 rows, left 1 in place" in out
    rows = registry.load_rows(repo / "reg.jsonl", repo, check_files=False)
    assert {(r.file, r.symbol) for r in rows if r.tool == "complexipy"} >= {("sample_src/moved.py", SYMBOL), ("sample_src/bad.py", "helper")}
    assert _run(repo, "check", *_scan_arg(repo)) == 0


def test_move_as_without_symbol_exits_2_and_writes_nothing(seeded, capsys):
    before = _registry_bytes(seeded)
    assert _run(seeded, "move", "sample_src/bad.py", "sample_src/moved.py", "--as", "x", *_scan_arg(seeded)) == 2
    assert "needs --symbol" in capsys.readouterr().err
    assert _registry_bytes(seeded) == before
