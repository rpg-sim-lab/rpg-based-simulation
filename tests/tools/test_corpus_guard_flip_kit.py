"""Offline checks of the corpus-guard flip kit (tools/rpg_measure/corpus_guard_flip, evidence branch evidence/corpus-guard-flip-kit). No simulation runs here and no archive is extracted."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import types
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[2]
KIT = REPO / "tools" / "rpg_measure" / "corpus_guard_flip"
CORPUS_TEST = REPO / "tests" / "unit" / "worldassembly" / "test_corpus_diversity.py"
ANCHORS = REPO / "tests" / "simulation_quality" / "fixtures" / "grade_anchors.json"
sys.path.insert(0, str(KIT))

import capture_plugin  # noqa: E402
import cells  # noqa: E402
import ci_extract  # noqa: E402
import driver  # noqa: E402
import summary  # noqa: E402
import versions  # noqa: E402


def _function_source(source: str, name: str) -> str:
    start = source.index(f"def {name}(")
    nxt = re.search(r"\n(?:@pytest|def |# -{20})", source[start + 1:])
    return source[start:start + 1 + nxt.start()] if nxt else source[start:]


def test_the_cells_are_five_guards_by_four_arms_and_the_two_c_arms_are_one_commit_in_two_dirs() -> None:
    """The cells are five guards by four arms and the two c arms are one commit in two dirs."""
    assert len(cells.TESTS) == 5 and len(cells.ARMS) == 4 and len(cells.all_cells()) == 20
    shas = dict(cells.ARMS)
    assert shas["C1_b18564299"] == shas["C2_b18564299"] == "b18564299"
    assert len({cells.cell_id(a, label) for a, label in cells.all_cells()}) == 20
    order = [a for a, _ in cells.ARMS]
    assert abs(order.index("C1_b18564299") - order.index("C2_b18564299")) > 1   # apart in time, so host drift shows in Q1


def test_every_guard_is_a_slow_test_of_the_corpus_module_and_asserts_the_pillars_the_kit_expects() -> None:
    """Every guard is a slow test of the corpus module and asserts the pillars the kit expects."""
    source, anchors = CORPUS_TEST.read_text(encoding="utf-8"), json.loads(ANCHORS.read_text(encoding="utf-8"))
    for _label, func, key, pillars in cells.TESTS:
        body = _function_source(source, func)
        assert "@pytest.mark.slow" in source[source.index(f"def {func}(") - 120:source.index(f"def {func}(")]
        assert set(re.findall(rf'_anchor\(\s*"{key}",\s*"([A-Z]+)"\)', body)) == set(pillars), func
        assert key in anchors and all(p in anchors[key] for p in pillars)


@pytest.mark.parametrize("case,verdict,reason", [
    ((0, "1 passed in 3s", False, 1), "PASS", None),
    ((1, "1 failed in 3s", False, 1), "FAIL", None),
    ((-9, "", False, 1), "VOID", "memory-kill"),
    ((137, "", False, 1), "VOID", "memory-kill"),
    ((1, "E   MemoryError", False, 1), "VOID", "memory-kill"),
    ((1, "", True, 1), "VOID", "timeout"),
    ((2, "usage error", False, 0), "VOID", "pytest rc 2 (not a test verdict)"),
    ((1, "1 failed", False, 0), "VOID", "the capture plugin never saw the test start"),
])
def test_a_cell_the_os_killed_or_that_never_ran_its_test_is_void_never_fail(case: tuple, verdict: str, reason: str | None) -> None:
    """A cell the os killed or that never ran its test is void never fail."""
    got = driver.classify(*case)
    assert got["verdict"] == verdict and got["void_reason"] == reason


def test_the_uv_lock_reader_finds_both_tools_and_a_mismatch_stops() -> None:
    """The uv lock reader finds both tools and a mismatch stops."""
    lock = versions.locked((REPO / "uv.lock").read_text(encoding="utf-8"))
    assert set(lock) == {"pytest", "mypy"}
    assert versions.mismatches(lock, dict(lock)) == []
    assert versions.mismatches(lock, {"pytest": lock["pytest"], "mypy": "0.0"}) == [f"mypy: uv.lock {lock['mypy']} != installed 0.0"]
    assert versions.mismatches(lock, {"pytest": lock["pytest"]}) == ["mypy: not importable by the interpreter"]


CI_LOG = """\
2026-12-15T05:45:31.8310891Z [isolated] tests/unit/worldassembly/test_corpus_diversity.py::test_hero_guild_routing_seed42_1000t_cognition_grade_stability
2026-12-15T05:46:09.4362890Z E   AssertionError:   hero_guild_routing_seed42_1000t COGNITION: pillar gained data (anchor is no-data, live='C'): re-anchor under a ruling -- {'event_count': 4, 'raw_score': -8.0, 'normalized_score': -0.0202, 'grade': 'C', 'loop_detected': True, 'status': 'ok', 'min_events': 3}
2026-12-15T05:46:09.4383704Z 1 failed, 1 warning in 36.85s
2026-12-15T05:46:43.6616807Z [isolated] tests/unit/worldassembly/test_corpus_diversity.py::test_urban_political_seed42_1000t_social_grade_stability
2026-12-15T05:47:44.1752842Z E   AssertionError: urban_political_seed42_1000t -- 1 pillar(s) drifted beyond evidence-derived score tolerance:
2026-12-15T05:47:44.1752843Z E       SOCIAL: mean_score=43.0380 across 1 trials outside tolerance of anchor_score=35.07155432595573 (abs_floor=0.05) -- per-trial values: [43.038]
2026-12-15T05:47:44.1754835Z E   assert not ['  SOCIAL: mean_score=43.0380 across 1 trials outside tolerance of anchor_score=35.07155432595573 (abs_floor=0.05) -- per-trial values: [43.038]']
2026-12-15T05:47:44.1779567Z 1 failed, 1 warning in 59.70s
2026-12-15T05:49:35.7776828Z [isolated] tests/unit/worldassembly/test_corpus_diversity.py::test_frontier_marches_seed42_200t_narrative_grade_stability
2026-12-15T05:50:44.7760550Z 1 passed, 1 warning in 17.00s
2026-12-15T05:50:44.9900564Z ============ 3 failed, 80 passed in 99s ==========================
"""


def test_the_ci_extract_splits_on_isolated_lines_stops_at_each_summary_and_reads_the_printed_values() -> None:
    """The ci extract splits on isolated lines stops at each summary and reads the printed values."""
    doc = ci_extract.extract(CI_LOG)["tests"]
    assert doc["HG42"]["verdict"] == "FAIL" and doc["HG42"]["live_pillar_dicts"][0]["normalized_score"] == -0.0202
    assert doc["URB42K"]["mean_score_failures"] == [{"pillar": "SOCIAL", "mean_score": 43.038, "trials": 1, "anchor_score": 35.07155432595573, "abs_floor": 0.05, "per_trial": [43.038]}]
    assert doc["FM42"]["verdict"] == "PASS" and doc["FM42"]["summary_line"] == "1 passed, 1 warning"   # not the full-suite line after it
    assert doc["FE123"]["verdict"] == "ABSENT" and doc["FLW123"]["verdict"] == "ABSENT"


def test_the_capture_wrappers_return_the_real_result_unchanged_and_record_the_values(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The capture wrappers return the real result unchanged and record the values."""
    monkeypatch.setenv("CGF_CAPTURE", str(tmp_path / "cap.jsonl"))
    seen = []

    def real_snap(label: str, target: dict, snap: Any, band: int = 1) -> str | None:
        seen.append(label)
        return None if target["grade"] == "A" else "  failed"

    def real_score(actual_score: float, anchor_score: float, abs_floor: float = 0.05, rel_pct: float = 0.2) -> bool:
        return abs(actual_score - anchor_score) <= max(abs_floor, rel_pct * abs(anchor_score))

    snap, score = capture_plugin.wrap_snap_failure(real_snap), capture_plugin.wrap_score(real_score)
    assert snap("trial 0 SOCIAL", {"status": "ok", "grade": "A", "score": 2.0, "abs_floor": 0.05}, {"grade": "B", "normalized_score": 1.9}) is None
    assert snap("k NARRATIVE", {"status": "ok", "grade": "C", "score": 1.0, "abs_floor": 0.05}, {"grade": "A", "normalized_score": 5.0}, 2) == "  failed"
    assert score(43.038, 35.07, abs_floor=0.05) is False and score(1.0, 1.0) is True
    rows = [json.loads(ln) for ln in (tmp_path / "cap.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["kind"] for r in rows] == ["band", "band", "score", "score"]
    assert rows[0]["live"] == {"grade": "B", "normalized_score": 1.9} and rows[1]["band"] == 2 and rows[1]["failure"] == "  failed"
    assert rows[2] == {"kind": "score", "actual": 43.038, "anchor": 35.07, "abs_floor": 0.05, "rel_pct": 0.2, "ok": False}


def test_a_capture_that_cannot_be_written_never_changes_the_verdict(monkeypatch: pytest.MonkeyPatch) -> None:
    """A capture that cannot be written never changes the verdict."""
    monkeypatch.setenv("CGF_CAPTURE", "/nonexistent-dir/cap.jsonl")
    snap = capture_plugin.wrap_snap_failure(lambda label, target, s, band=1: "x")
    with pytest.raises(OSError):   # an unwritable capture file is loud (the cell is VOID: no installed/band record); it is never swallowed into a wrong verdict
        snap("l", {"status": "ok"}, {"grade": "A", "normalized_score": 1.0})


def _cell(out: Path, where: tuple, outcome: tuple, reason: str | None = None) -> None:
    """One fake cell dir: ``where`` = (arm, label), ``outcome`` = (verdict, score)."""
    (arm, label), (verdict, score), grade = where, outcome, "B"
    d = out / "cells" / cells.cell_id(arm, label)
    d.mkdir(parents=True)
    rc = {"PASS": 0, "FAIL": 1, "VOID": -9}[verdict]
    (d / "cell.json").write_text(json.dumps({"cell": cells.cell_id(arm, label), "arm": arm, "label": label, "verdict": verdict, "void_reason": reason, "rc": rc, "wall_s": 1.0, "peak_rss_mb": 10.0, "pytest_summary": "", "tree_ok": True}), encoding="utf-8")
    cap = [{"kind": "band", "label": "trial 0 SOCIAL", "anchor": {"status": "ok", "grade": "A", "score": 35.0, "abs_floor": 0.05}, "live": {"grade": grade, "normalized_score": score}, "band": 1, "failure": None},
           {"kind": "score", "actual": score, "anchor": 35.0, "abs_floor": 0.05, "rel_pct": 0.2, "ok": abs(score - 35.0) <= 7.0}]
    (d / "capture.jsonl").write_text("\n".join(json.dumps(r) for r in cap) + "\n", encoding="utf-8")


def test_the_summary_compares_the_two_same_commit_arms_and_lists_a_void_cell_without_counting_it_a_fail(tmp_path: Path) -> None:
    """The summary compares the two same commit arms and lists a void cell without counting it a fail."""
    out = tmp_path / "out"
    for arm in ("A_0d1171961", "B_8701f6b36", "C1_b18564299"):
        _cell(out, (arm, "URB42K"), ("PASS", 36.0))
    _cell(out, ("C2_b18564299", "URB42K"), ("VOID", 0.0), reason="memory-kill")
    _cell(out, ("A_0d1171961", "FM42"), ("PASS", 36.0))
    _cell(out, ("C1_b18564299", "FM42"), ("FAIL", 43.038))
    _cell(out, ("C2_b18564299", "FM42"), ("PASS", 36.0))
    ci = {"head_sha": "b185", "run_conclusion": "failure", "job_conclusion": "failure", "tests": {t[0]: {"verdict": "FAIL", "mean_score_failures": [{"pillar": "SOCIAL", "mean_score": 43.038}], "live_pillar_dicts": []} for t in cells.TESTS}}
    doc = summary.build(out, ci)
    assert doc["q1_same_commit"]["URB42K"][0].startswith("not comparable") and "VOID" in doc["q1_same_commit"]["URB42K"][0]
    assert any("verdict FAIL != PASS" in d for d in doc["q1_same_commit"]["FM42"])
    assert doc["cells"]["C2_b18564299__URB42K"]["verdict"] == "VOID" and "C1_b18564299__HG42" in doc["missing"]
    assert doc["q2"]["FM42"]["C1_b18564299"] == []                                           # CI printed 43.038 and C1 measured 43.038 (compared at CI's 4 decimals)
    assert doc["q2"]["FM42"]["C2_b18564299"] == ["verdict: CI FAIL, C2_b18564299__FM42 PASS", "SOCIAL mean score: CI 43.038, C2_b18564299__FM42 36.0"]
    assert doc["q2"]["URB42K"]["C2_b18564299"] == ["C2_b18564299__URB42K is VOID (memory-kill): not comparable"]
    text = summary.render(doc, ci)
    assert "VOID: memory-kill" in text and "MISSING cells" in text and "A/36.0000" not in text and "B/36.0000 | A/35.0000" in text


def test_the_runs_the_engine_writes_into_an_archive_are_moved_out_and_nothing_is_deleted(tmp_path: Path) -> None:
    """The runs the engine writes into an archive are moved out and nothing is deleted."""
    tree = tmp_path / "tree"
    (tree / "data" / "runs" / "run_1").mkdir(parents=True)
    (tree / "data" / "runs" / "run_1" / "f.jsonl").write_text("x", encoding="utf-8")
    assert driver.move_runs_out(tree, tmp_path / "cell" / "after") is True
    assert not (tree / "data" / "runs").exists() and (tmp_path / "cell" / "after" / "runs" / "run_1" / "f.jsonl").read_text(encoding="utf-8") == "x"
    assert driver.move_runs_out(tree, tmp_path / "cell" / "again") is False


def test_the_dry_run_prints_the_twenty_cells_and_writes_nothing(tmp_path: Path) -> None:
    """The dry run prints the twenty cells and writes nothing."""
    root = tmp_path / "root"
    env = {**os.environ, "CGF_ROOT": str(root), "CGF_PY": sys.executable, "CGF_REPO": str(REPO)}
    done = subprocess.run(["bash", str(KIT / "launch.sh"), "--dry-run"], capture_output=True, text=True, env=env, check=False)
    assert done.returncode == 0, done.stderr
    assert done.stdout.count("\ncell ") == 20 and "DRY RUN" in done.stdout and "MemoryMax=3G -p MemorySwapMax=0 taskset -c 4-5" in done.stdout
    assert not root.exists()


def test_the_launcher_refuses_a_run_without_a_go_reference_and_never_reuses_a_root(tmp_path: Path) -> None:
    """The launcher refuses a run without a go reference and never reuses a root."""
    env = {**os.environ, "CGF_ROOT": str(tmp_path), "CGF_PY": sys.executable}
    assert subprocess.run(["bash", str(KIT / "launch.sh"), "run"], capture_output=True, text=True, env=env, check=False).returncode == 3
    again = subprocess.run(["bash", str(KIT / "launch.sh"), "run", "GO-ref"], capture_output=True, text=True, env=env, check=False)
    assert again.returncode == 3 and "exists (a used root is never reused)" in again.stdout


def test_a_src_module_loaded_from_outside_the_archive_is_foreign_and_makes_the_cell_void(tmp_path: Path) -> None:
    """Foreign source import control."""
    tree, main = tmp_path / "archive", tmp_path / "main"
    (tree / "src").mkdir(parents=True)
    (main / "src" / "core").mkdir(parents=True)
    own = types.ModuleType("src")
    own.__file__ = str(tree / "src" / "__init__.py")
    ns = types.ModuleType("src.core")
    ns.__path__ = [str(main / "src" / "core")]   # a namespace package the editable finder resolved to the main checkout
    ok = types.ModuleType("src.engine")
    ok.__file__ = str(tree / "src" / "engine" / "kernel.py")
    other = types.ModuleType("json")
    found = capture_plugin.src_origins({"src": own, "src.core": ns, "src.engine": ok, "json": other}, str(tree))
    assert found["foreign"] == [("src.core", str(main / "src" / "core"))] and len(found["entries"]) == 3
    assert capture_plugin.src_origins({"src": own, "src.engine": ok}, str(tree))["foreign"] == []
    assert driver.classify(0, "1 passed", False, 1, len(found["foreign"])) == {"verdict": "VOID", "void_reason": "foreign source import: 1 src module path(s) outside the archive"}
    assert driver.classify(0, "1 passed", False, 1, 0)["verdict"] == "PASS"


def test_the_ci_extract_records_the_job_id_and_the_sha256_of_the_log_it_read(tmp_path: Path) -> None:
    """A fixed input for Q2."""
    log = tmp_path / "ci.log"
    log.write_text(CI_LOG, encoding="utf-8")
    out = tmp_path / "x.json"
    assert ci_extract.main(["--log", str(log), "--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["log_sha256"] == hashlib.sha256(CI_LOG.encode("utf-8")).hexdigest()


def test_a_killed_or_timed_out_cell_with_no_origins_record_keeps_its_own_reason() -> None:
    """The control's reason never hides the real cause."""
    assert driver.classify(-9, "", False, 1, None)["void_reason"] == "memory-kill"
    assert driver.classify(1, "E MemoryError", False, 1, None)["void_reason"] == "memory-kill"
    assert driver.classify(1, "", True, 1, None)["void_reason"] == "timeout"
    assert driver.classify(2, "", False, 1, None)["void_reason"] == "pytest rc 2 (not a test verdict)"
    assert driver.classify(1, "1 failed", False, 0, None)["void_reason"] == "the capture plugin never saw the test start"
    assert driver.classify(1, "1 failed", False, 1, None) == {"verdict": "VOID", "void_reason": "no src_origins record: the source-tree control did not run"}
    assert driver.classify(1, "1 failed", False, 1, 2)["void_reason"].startswith("foreign source import: 2")
