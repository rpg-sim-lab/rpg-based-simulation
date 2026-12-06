"""The GF123 / FE42 attribution kit measures what it claims (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, Scope B).

Offline: hand-made arm documents and event logs, a fake hub; no engine run.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType, SimpleNamespace

from src.simulation_quality.pillars import PillarId

KIT = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure"


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, KIT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


spy = _load("corpus_test_tally_spy")
summary = _load("corpus_attribution_summary")


def _arm(test: str, verdict: str, **kw: object) -> dict:
    score, grade, digest, anchor = kw.get("score", 1.0), kw.get("grade", "A"), kw.get("digest", "d"), kw.get("anchor", ("A", 1.0))
    pillar = {"raw_score": score * 200, "event_count": 10, "normalized_score": score, "grade": grade, "status": "ok", "last_event_tick": 200, "tick": 200}
    return {"test": test, "verdict": verdict, "verdict_detail": "", "positive_control": "PASS", "problems": [], "event_digest": digest,
            "anchors": {"NARRATIVE": {"grade": anchor[0], "score": anchor[1]}, "COMBAT": {"grade": anchor[0], "score": anchor[1]}},
            "reports": [{"tick": 200, "pillars": {"NARRATIVE": pillar, "COMBAT": dict(pillar)}}]}


def test_gate0_is_deterministic_only_when_verdict_values_and_digest_all_agree() -> None:
    assert summary.gate0(_arm("FE42", "FAIL"), _arm("FE42", "FAIL")) == ("DETERMINISTIC", [])
    outcome, diffs = summary.gate0(_arm("FE42", "FAIL"), _arm("FE42", "FAIL", score=1.5))
    assert outcome == "FLAKY" and any(d.startswith("NARRATIVE.normalized_score") for d in diffs)
    outcome, diffs = summary.gate0(_arm("FE42", "PASS"), _arm("FE42", "FAIL", digest="e"))
    assert outcome == "FLAKY" and diffs == ["verdict PASS vs FAIL", "event digest d vs e"]  # a verdict difference is FLAKY even with a digest difference
    assert summary.gate0(_arm("FE42", "FAIL"), None)[0] == "MISSING"


def test_gate1_needs_a_pass_at_the_last_green_and_a_fail_at_the_first_red() -> None:
    assert summary.gate1(_arm("GF123", "PASS"), _arm("GF123", "FAIL")) == ("WINDOW-OK", [])
    outcome, why = summary.gate1(_arm("GF123", "FAIL"), _arm("GF123", "FAIL"))
    assert outcome == "WINDOW-WRONG" and why == ["2df2a59a6 gave FAIL, expected PASS"]
    void = dict(_arm("GF123", "PASS"), positive_control="FAIL")
    assert summary.gate1(void, _arm("GF123", "FAIL"))[0] == "MISSING"


def test_the_346_verdict_names_the_first_bad_commit() -> None:
    assert summary.first_bad(_arm("FE42", "FAIL")) == "346c2dc78 (#955)"
    assert summary.first_bad(_arm("FE42", "PASS")) == "c505357b3 (#963)"
    assert summary.first_bad(None).startswith("UNDECIDED")


def test_the_rule_is_band_then_the_wider_of_005_and_20_percent() -> None:
    assert summary.fits({"normalized_score": 2.0, "grade": "S"}, {"grade": "S", "score": 2.2778}) is True  # within 20%
    assert summary.fits({"normalized_score": 1.7, "grade": "A"}, {"grade": "S", "score": 2.2778}) is False  # 25% off, band ok
    assert summary.fits({"normalized_score": 1.7, "grade": "C"}, {"grade": "A", "score": 1.715}) is False  # two grades off
    assert summary.fits({"normalized_score": 0.04, "grade": "B"}, {"grade": "B", "score": 0.0}) is True  # the 0.05 floor
    assert summary.fits({"normalized_score": None, "grade": None}, {"grade": "B", "score": 0.3}) is None


def test_the_rule_must_reproduce_the_test_verdict_on_its_own_anchor() -> None:
    assert summary.rule_check(_arm("FE42", "PASS")) is None
    assert "RULE MISMATCH" in summary.rule_check(_arm("FE42", "FAIL"))  # 1.0 vs anchor 1.0 fits, but the test said FAIL


def test_the_event_digest_ignores_only_event_id_and_run_id(tmp_path: Path) -> None:
    def log(name: str, rows: list) -> str:
        path = tmp_path / name
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return str(path)

    a = log("a", [{"event_id": "1", "run_id": "r1", "tick": 1, "event_type": "x", "payload": {"v": 1}}])
    b = log("b", [{"event_id": "2", "run_id": "r2", "tick": 1, "event_type": "x", "payload": {"v": 1}}])
    c = log("c", [{"event_id": "1", "run_id": "r1", "tick": 1, "event_type": "x", "payload": {"v": 2}}])
    assert spy.event_digest(a) == spy.event_digest(b)
    assert spy.event_digest(a)[0] != spy.event_digest(c)[0]
    assert spy.event_digest(a)[1] == {"x": 1}


def test_the_wraps_record_each_report_and_run_dir_and_the_control_checks_raw_over_d() -> None:
    acc = SimpleNamespace(last_event_tick=150)
    pid = PillarId.NARRATIVE
    snap = SimpleNamespace(raw_score=300.0, event_count=12, normalized_score=2.0, grade="S", status="ok", min_events=3)
    hub = SimpleNamespace(_tick=200, _accumulators={pid: acc}, get_quality_report=lambda: SimpleNamespace(pillars={"NARRATIVE": snap}))
    capture = spy.Capture()
    built_hub, _ = capture.wrap_build_hub(lambda *a, **k: (hub, "persistence"))("w", "dir", "id")
    built_hub.get_quality_report()
    capture.wrap_run_engine(lambda *a, **k: ("data/runs/x", 1.0, "id"))("w", 1, 200)
    assert capture.run_dirs == ["data/runs/x"]
    assert capture.reports[0]["pillars"]["NARRATIVE"]["denominator"] == 150
    assert spy.positive_control(capture) == []  # 300 / 150 == 2.0
    snap.normalized_score = 1.5
    built_hub.get_quality_report()
    problems = spy.positive_control(capture)
    assert any("2 quality report(s)" in p for p in problems) and any("raw/D" in p for p in problems)


def test_a_digest_only_difference_is_its_own_outcome_with_the_first_field_path(tmp_path: Path) -> None:
    def kept(name: str, stamp: str) -> str:
        run = tmp_path / name / "engine_data_runs" / "run"
        run.mkdir(parents=True)
        rows = [{"event_id": name, "run_id": name, "tick": 1, "event_type": "x", "payload": {"v": 1}},
                {"event_id": name, "run_id": name, "tick": 2, "event_type": "y", "payload": {"meta": {"created_at": stamp}}}]
        (run / "simulation_events.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        return str(tmp_path / name / "engine_data_runs")

    a = dict(_arm("GF123", "FAIL"), engine_runs_moved_to=kept("a", "t1"))
    b = dict(_arm("GF123", "FAIL", digest="e"), engine_runs_moved_to=kept("b", "t2"))
    outcome, detail = summary.gate0(a, b)
    assert outcome == "DIGEST-ONLY"
    assert detail[1] == "1 differing event row(s) of 2, row counts 2 vs 2; first at row 1 (tick 2, y): payload.meta.created_at"
    assert summary.gate0(a, dict(b, verdict="PASS"))[0] == "FLAKY"  # any verdict or pillar difference still stops the test


def test_the_first_differing_path_walks_dicts_and_lists_in_sorted_key_order() -> None:
    assert summary.first_path({"a": 1, "b": [1, {"c": 2}]}, {"a": 1, "b": [1, {"c": 3}]}) == "b[1].c"
    assert summary.first_path({"a": 1}, {"a": 1, "z": 0}) == "z"
    assert summary.first_path([1, 2], [1]) == "[len 2 vs 1]"
    assert summary.first_path({"a": 1}, {"a": 1}) is None


def test_the_one_tree_read_judges_each_test_pillar_against_that_tree_own_anchor(tmp_path: Path) -> None:
    fe42 = dict(_arm("FE42", "FAIL", score=1.59, anchor=("S", 2.2778)), verdict_detail="NARRATIVE: mean_score=1.5900 outside tolerance")
    fe123 = dict(_arm("FE123", "PASS"), anchors={"COMBAT": {"grade": "A", "score": 1.0}, "PROGRESSION": {"grade": "A", "score": 1.0},
                                                   "NARRATIVE": {"grade": "A", "score": 1.0}})
    fe123["reports"][0]["pillars"]["PROGRESSION"] = dict(fe123["reports"][0]["pillars"]["NARRATIVE"])
    for doc in (fe42, fe123):
        (tmp_path / f"{doc['test']}_tree").mkdir()
        (tmp_path / f"{doc['test']}_tree" / "corpus_tally.json").write_text(json.dumps(doc))
    lines = summary.single_section("FE42", str(tmp_path), "fbc9e2f0e")
    assert "- SINGLE FE42 FAIL: NARRATIVE: mean_score=1.5900 outside tolerance" in lines
    assert "- PILLAR FE42 NARRATIVE live 1.590000 A vs own anchor S 2.277800: fits NO" in lines
    assert not any("RULE MISMATCH" in line for line in lines)
    assert [line for line in summary.single_section("FE123", str(tmp_path), "t") if line.startswith("- PILLAR")] == [
        f"- PILLAR FE123 {p} live 1.000000 A vs own anchor A 1.000000: fits yes" for p in ("COMBAT", "PROGRESSION", "NARRATIVE")]
    assert summary.single_section("GF123", str(tmp_path), "t")[2] == "- SINGLE GF123 MISSING: the arm is missing or VOID"


def test_the_spy_knows_the_three_corpus_tests_by_their_own_function_names() -> None:
    assert spy.TESTS["FE123"] == ("test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability", "frontier_extended_seed123_200t")
    assert set(summary.TEST_PILLARS) == {"GF123", "FE42", "FE123"} <= set(spy.TESTS)   # the pass kit adds URB42, FLW123, URB123 and HERO to the spy


def test_the_sweep_names_one_step_or_steps_and_never_hides_a_missing_arm() -> None:
    start, mid, end = ("A",), ("B",), ("C",)
    assert summary.change_point(start, end, [("a01", start), ("a02", end), ("a03", end)]) == (
        "ONE STEP at a02: the start value before it, the end value from it on")
    assert summary.change_point(start, end, [("a01", mid), ("a02", end)]) == "IN STEPS: leaves the start value at a01, first reaches the end value at a02"
    assert summary.change_point(start, end, [("a01", end), ("a02", mid), ("a03", end)]).startswith("IN STEPS: leaves the start value at a01, first reaches")
    assert summary.change_point(start, end, [("a01", start), ("a02", None), ("a03", end)]) == (
        "ONE STEP at a03: the start value before it, the end value from it on; missing or VOID arms: a02")
    assert summary.change_point(start, end, [("a01", start)]) == "NO ARM leaves the start value"
    assert summary.change_point(start, end, [("a01", mid)]) == "leaves at a01, but NO ARM reaches the end value"
    assert summary.change_point(None, end, []).startswith("UNDECIDED")


def test_the_sweep_section_reads_start_end_and_each_arm(tmp_path: Path) -> None:
    def put(name: str, doc: dict) -> None:
        (tmp_path / name).mkdir(parents=True)
        (tmp_path / name / "corpus_tally.json").write_text(json.dumps(doc))

    put("FE42_tree", _arm("FE42", "PASS", score=2.28, grade="S"))
    put("FE42_mid", _arm("FE42", "FAIL", score=1.59))
    put("FE42_a01", _arm("FE42", "PASS", score=2.28, grade="S"))
    put("FE42_a02", _arm("FE42", "FAIL", score=1.59))
    lines = summary.sweep_section("FE42", str(tmp_path), [("a01", "1" * 40), ("a02", "2" * 40), ("a03", "3" * 40)], str(tmp_path), str(tmp_path))
    assert lines[2] == "- SWEEP FE42 ONE STEP at a02: the start value before it, the end value from it on; missing or VOID arms: a03"
    assert "| a03 | 333333333 | MISSING/VOID |" in [line[: len("| a03 | 333333333 | MISSING/VOID |")] for line in lines]
