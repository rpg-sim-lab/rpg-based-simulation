"""Tests of the held-rows re-anchor kit (tools/rpg_measure/held_rows_reanchor). Nothing here runs a simulation."""
from __future__ import annotations

import os
import shutil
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
    assert result["projected_new_bytes"] == pytest.approx(1.2e9) and result["free_gb_after"] == pytest.approx(8.8) and result["gate_ok"] is True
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
    assert summary.one_cell(key, "COMBAT", found, anchors, [], ("HOLD", "no data"), [])["proposed_action"] == "HOLD-fixed (no data)"
    full = {(key, k): _doc(key, k, "B", 0.7, 9) for k in cells.KS}
    done = summary.one_cell(key, "COMBAT", full, anchors, [], None, [])
    assert done["proposed_action"] == "RE-ANCHOR" and done["in_band_of_9"] == 9 and done["k1_8"]["median"] == 0.7


def test_selfcheck_asserts_the_exact_ruled_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    if not HAS_BASE:
        pytest.skip("BASE commit not in this checkout")
    held, anchors, line = cells.load(REPO)
    assert cells.EXPECTED == {"held_rows": 103, "keys": 81, "runs_planned": 729, "guard_cells": 8, "h1139_cells": 5, "at_the_line_cells": 11}
    monkeypatch.setitem(cells.EXPECTED, "keys", 80)
    with pytest.raises(AssertionError, match="differ from the ruled ones"):
        cells.selfcheck(held, anchors, line)
    assert cells.main(["selfcheck", "--repo", REPO]) == 1


@pytest.mark.parametrize("mode", ["dry", "pilot", "run"])
def test_launcher_aborts_in_every_mode_when_selfcheck_fails(tmp_path: Path, mode: str) -> None:
    root = tmp_path / "root"
    env = {**os.environ, "HRR_PY": "/bin/false", "HRR_ROOT": str(root), "HRR_REPO": REPO}
    proc = subprocess.run(["bash", str(KIT / "launch.sh"), mode, "GO-ref"], env=env, capture_output=True, text=True, check=False)
    assert proc.returncode == 3 and "selfcheck failed" in proc.stdout and not root.exists()


def test_existing_cell_dir_is_never_a_cell_to_run_again(tmp_path: Path) -> None:
    (tmp_path / "out" / "cells" / "a_seed1_200t__k1").mkdir(parents=True)
    assert driver.existing_cell(tmp_path, "a_seed1_200t", 1) and not driver.existing_cell(tmp_path, "a_seed1_200t", 2)
    assert not driver.done_ok(tmp_path, "a_seed1_200t", 1)
    assert summary.incomplete_dirs(tmp_path / "out") == ["a_seed1_200t__k1"]


def test_rc0_run_with_a_memory_marker_stays_void_and_is_flagged() -> None:
    result = driver.classify(0, "Killed by a user", False, "r1", [], True)
    assert result["verdict"] == "VOID" and "possible false positive" in str(result["void_reason"])
    assert driver.classify(-9, "", False, None, None, True)["void_reason"] == "memory-kill"


def test_tests_problems_lists_every_reason_to_exit_non_zero() -> None:
    assert driver.tests_problems(0, 5, 5, [], [], [], True, True) == []
    found = driver.tests_problems(2, 0, 3, ["n1"], ["n2"], ["n3"], False, False)
    assert len(found) == 8 and any("collect-only exited 2" in f for f in found) and any("zero tests" in f for f in found) and any("!= sum" in f for f in found)
    assert driver.tests_problems(0, 5, 4, [], [], [], True, True) == ["collected 5 != sum of outcomes 4"]


def test_status_field_decides_ok_vs_no_data_and_fallbacks_are_counted() -> None:
    fallbacks: list = []
    assert summary.has_data({"status": "ok", "events": 0}, fallbacks) is True
    assert summary.has_data({"status": "no-data", "events": 99}, fallbacks) is False
    assert fallbacks == []
    assert summary.has_data({"events": 3, "min_events": 3}, fallbacks) is True and summary.has_data({"events": 2}, fallbacks) is False
    assert fallbacks == ["status absent", "status absent"]


def test_summary_nits_hold_fixed_n_scored_hashes_and_false_kill(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cells, "GUARDS", ())
    monkeypatch.setattr(cells, "H1139", ())
    key = "a_seed1_200t"
    anchors = {key: {"COMBAT": {"grade": "B", "score": 0.7}}}
    found = {(key, k): _doc(key, k, "B", 0.7, 9) for k in cells.KS}
    for k in cells.KS:
        found[(key, k)]["row"]["pillars"]["COMBAT"]["status"] = "ok"
        found[(key, k)]["row"]["end_state_hash"] = "h1" if k < 4 else "h2"
    line = summary.one_cell(key, "COMBAT", found, anchors, [], ("HOLD", "no data"), [])
    assert line["proposed_action"] == "HOLD-fixed (no data)" and line["n_scored"] == 9 and line["end_state_hashes"] == ["h1", "h2"] and line["status_fallbacks"] == 0
    found[(key, 3)] = dict(_doc(key, 3, None, None, None, verdict="VOID"), rc=0, void_reason="memory marker in the log of an rc 0 run (possible false positive)")
    result = summary.summarize(found, [cells.Held("x", key, "COMBAT")], anchors, [])
    assert result["possible_false_kill"][0]["cell"] == f"{key}__k3" and result["distinct_end_state_hashes_per_key"] == {key: 2}


def test_extract_checks_the_archive_exit_code() -> None:
    assert "pipefail" in (KIT / "driver.py").read_text(encoding="utf-8")


def _fake_runs(path: Path) -> Path:
    (path / "r1").mkdir(parents=True)
    (path / "r1" / "chunk_0001.json").write_text("{" + '"a": 1,' * 500 + '"z": 2}', encoding="utf-8")
    (path / "r1" / "summary.json").write_text("{}", encoding="utf-8")
    return path


def test_archive_runs_compresses_verifies_then_removes_the_raw_copy(tmp_path: Path) -> None:
    src = _fake_runs(tmp_path / "runs")
    result = driver.archive_runs(src, tmp_path / "runs.tar.gz")
    assert result["compress"] == "ok" and result["reason"] is None and not src.exists()
    assert result["archive_members"] == result["source_members"] == 4 and 0 < result["run_bytes_gz"] < result["run_bytes_raw"] and len(result["archive_sha256"]) == 64 and result["compress_s"] >= 0
    assert subprocess.run(["tar", "-tzf", str(tmp_path / "runs.tar.gz")], capture_output=True, check=False).returncode == 0


def test_member_count_mismatch_keeps_the_raw_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = _fake_runs(tmp_path / "runs")
    monkeypatch.setattr(driver, "count_members", lambda _p: 99)
    result = driver.archive_runs(src, tmp_path / "runs.tar.gz")
    assert result["compress"] == "failed" and "member count" in result["reason"] and (src / "r1" / "chunk_0001.json").exists()


def test_failed_tar_listing_keeps_the_raw_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = _fake_runs(tmp_path / "runs")
    real = subprocess.run
    monkeypatch.setattr(driver.subprocess, "run", lambda cmd, **kw: real(["false"], **kw) if cmd[:2] == ["tar", "-tzf"] else real(cmd, **kw))
    result = driver.archive_runs(src, tmp_path / "runs.tar.gz")
    assert result["compress"] == "failed" and "tar -tzf rc" in result["reason"] and (src / "r1" / "summary.json").exists()


def test_unwritable_destination_fails_without_touching_the_source(tmp_path: Path) -> None:
    src = _fake_runs(tmp_path / "runs")
    result = driver.archive_runs(src, tmp_path / "no_such_dir" / "runs.tar.gz")
    assert result["compress"] == "failed" and src.exists()


def test_projection_uses_gz_bytes_with_a_margin_and_counts_compression_time() -> None:
    ok = {"verdict": "OK", "ticks": 1000, "run_bytes": 10_000_000, "wall_s": 100.0, "compress_s": 20.0}
    result = driver.projection([ok], all_ticks=100_000, finished_bytes=0, free=10.0, workers=2)
    assert result["margin"] == 1.2 and result["projected_new_bytes"] == pytest.approx(1.2e9) and result["wall_s_per_tick"] == pytest.approx(0.12)


def test_cell_json_carries_the_compression_fields() -> None:
    src = (KIT / "driver.py").read_text(encoding="utf-8")
    for field in ("run_bytes_raw", "run_bytes_gz", "archive_members", "source_members", "archive_sha256", "compress_s", "compress_reason"):
        assert f'"{field}"' in src


def test_summary_counts_cells_that_failed_to_compress(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cells, "GUARDS", ())
    monkeypatch.setattr(cells, "H1139", ())
    key = "a_seed1_200t"
    found = {(key, 0): dict(_doc(key, 0, "B", 0.7, 9), compress="failed", compress_reason="x")}
    assert summary.summarize(found, [], {}, [])["compress_failed"] == [f"{key}__k0"]


def test_launcher_names_the_hygiene_wording_and_requires_the_kit_commit() -> None:
    hygiene = "data/runs is moved out of the tree, compressed, and the raw copy is removed only after the archive is verified; nothing is deleted uncompressed."
    assert hygiene in (KIT / "launch.sh").read_text(encoding="utf-8") and hygiene in (KIT / "README.md").read_text(encoding="utf-8")
    assert "reanchor-held-rows-2" in (KIT / "launch.sh").read_text(encoding="utf-8")
