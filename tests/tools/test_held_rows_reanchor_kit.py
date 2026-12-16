"""Tests of the held-rows re-anchor kit (tools/rpg_measure/held_rows_reanchor). Nothing here runs a simulation."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure" / "held_rows_reanchor"
sys.path.insert(0, str(KIT))

import cells  # noqa: E402
import driver  # noqa: E402
import run_one  # noqa: E402
import summary  # noqa: E402

REPO = os.environ.get("HRR_REPO", str(Path(__file__).resolve().parents[2]))
HAS_BASE = subprocess.run(["git", "-C", REPO, "cat-file", "-e", f"{cells.BASE}^{{commit}}"], capture_output=True, check=False).returncode == 0
needs_base = pytest.mark.skipif(not HAS_BASE, reason="BASE commit not in this checkout")


@needs_base
def test_selfcheck_maps_every_row_guard_and_1139_cell_to_planned_runs() -> None:
    held, anchors, line = cells.load(REPO)
    counts = cells.selfcheck(held, anchors, line)
    assert (counts["held_rows"], counts["keys"], counts["runs_planned"], counts["rows_mapped"]) == (103, 81, 729, 103)
    assert counts["guard_cells"] == 8 and counts["h1139_cells"] == 5 and counts["at_the_line_not_held_rows"] == []


@needs_base
def test_tracked_row_key_map_is_current() -> None:
    held, _anchors, _line = cells.load(REPO)
    assert (KIT / cells.MAP_NAME).read_text(encoding="utf-8") == cells.render_map(cells.row_key_map(held))


def test_selfcheck_refuses_a_row_without_an_anchor() -> None:
    held = [cells.Held("faction", "a_seed1_200t", "FACTION")]
    with pytest.raises(AssertionError):
        cells.selfcheck(held, {}, [])


def test_plan_has_no_cell_twice_and_workers_cover_it_exactly() -> None:
    keys = ["a_seed1_200t", "b_seed2_2000t", "c_seed3_500t"]
    plan = cells.all_cells(keys)
    assert len(plan) == len(set(plan)) == 27
    shares = cells.partition(plan, 2)
    assert sorted(sum(shares, [])) == sorted(plan) and abs(len(shares[0]) - len(shares[1])) <= 1
    assert cells.pilot_cells(keys) == [("b_seed2_2000t", 1), ("a_seed1_200t", 1)]


def test_ticks_of_refuses_a_non_key() -> None:
    assert cells.ticks_of("urban_political_seed42_1000t") == 1000
    with pytest.raises(ValueError):
        cells.ticks_of("urban_political_1000t")


@pytest.mark.parametrize("rc,log,timed_out,run_id,foreign,tree_ok,verdict,reason", [
    (0, "", False, "r1", [], True, "OK", None),
    (0, "", True, "r1", [], True, "VOID", "timeout"),
    (-9, "", False, None, None, True, "VOID", "memory-kill"),
    (1, "MemoryError", False, None, None, True, "VOID", "memory-kill"),
    (1, "boom", False, None, None, True, "VOID", "exit rc 1"),
    (0, "", False, None, [], True, "VOID", "no data/runs id in stdout"),
    (0, "", False, "r1", None, True, "VOID", "no src_origins record: the source-tree control did not run"),
    (0, "", False, "r1", ["src.x: /elsewhere"], True, "VOID", "foreign source import: 1 src path(s) outside the tree"),
    (0, "", False, "r1", [], False, "VOID", "the tree differs from git ls-tree after the cell"),
])
def test_classify_never_calls_a_broken_cell_ok(rc, log, timed_out, run_id, foreign, tree_ok, verdict, reason) -> None:  # type: ignore[no-untyped-def]
    assert driver.classify(rc, log, timed_out, run_id, foreign, tree_ok) == {"verdict": verdict, "void_reason": reason}


def test_foreign_origins_names_only_src_modules_outside_the_tree(tmp_path: Path) -> None:
    inside, outside = tmp_path / "src" / "a.py", Path("/elsewhere/src/b.py")

    class Mod:
        def __init__(self, file: str) -> None:
            self.__file__ = file

    modules = {"src.a": Mod(str(inside)), "src.b": Mod(str(outside)), "json": Mod("/usr/lib/json.py")}
    assert run_one.foreign_origins(tmp_path, modules) == [f"src.b: {outside}"]


def test_projection_gates_on_free_disk_after_the_whole_plan() -> None:
    ok = {"verdict": "OK", "ticks": 1000, "run_bytes": 10_000_000, "wall_s": 100.0}
    result = driver.projection([ok], all_ticks=100_000, finished_bytes=0, free=10.0, workers=2)
    assert result["projected_new_bytes"] == 1e9 and result["free_gb_after"] == 9.0 and result["gate_ok"] is True
    assert driver.projection([ok], 100_000, 0, 4.5, 2)["gate_ok"] is False
    assert driver.projection([dict(ok, verdict="VOID")], 1, 0, 100.0, 2)["gate_ok"] is False


def test_outcomes_reads_pytest_summary_line() -> None:
    assert driver.outcomes("x\n2 passed, 1 failed, 3 deselected in 4.0s\n") == {"passed": 2, "failed": 1, "deselected": 3}


def _doc(key: str, k: int, grade, norm, events, verdict: str = "OK") -> dict:  # type: ignore[no-untyped-def]
    row = {"pillars": {"COMBAT": {"grade": grade, "norm": norm, "events": events, "min_events": 3}}} if verdict == "OK" else None
    return {"cell": cells.cell_id(key, k), "key": key, "k": k, "verdict": verdict, "wall_s": 10.0, "peak_rss_mb": 100.0, "row": row}


def test_summary_marks_at_the_line_only_for_the_11_and_straddles_elsewhere() -> None:
    key = "a_seed1_200t"
    anchors = {key: {"COMBAT": {"grade": "B", "score": 0.7}}}
    found = {(key, k): _doc(key, k, "B" if k % 2 else None, 0.7 if k % 2 else None, 5 if k % 2 else 1) for k in cells.KS}
    flagged = summary.one_cell(key, "COMBAT", found, anchors, [(key, "COMBAT")], None, [])
    other = summary.one_cell(key, "COMBAT", found, anchors, [], None, [])
    assert (flagged["at_the_line"], flagged["proposed_action"]) == ("yes", "AT_THE_LINE")
    assert (other["at_the_line"], other["proposed_action"]) == ("no", "HELD-straddle")


def test_summary_void_run_makes_the_cell_incomplete_and_fixed_actions_win() -> None:
    key = "a_seed1_200t"
    anchors = {key: {"COMBAT": {"grade": "B", "score": 0.7}}}
    found = {(key, k): _doc(key, k, "B", 0.7, 9) for k in cells.KS}
    found[(key, 4)] = _doc(key, 4, None, None, None, verdict="VOID")
    assert summary.one_cell(key, "COMBAT", found, anchors, [], None, [])["proposed_action"] == "INCOMPLETE"
    assert summary.one_cell(key, "COMBAT", found, anchors, [], ("HOLD", "no data"), [])["proposed_action"] == "HOLD (no data)"
    full = {(key, k): _doc(key, k, "B", 0.7, 9) for k in cells.KS}
    done = summary.one_cell(key, "COMBAT", full, anchors, [], None, [])
    assert done["proposed_action"] == "RE-ANCHOR" and done["in_band_of_9"] == 9 and done["k1_8"]["median"] == 0.7
