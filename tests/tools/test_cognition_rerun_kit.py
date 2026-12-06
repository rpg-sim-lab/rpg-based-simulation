"""Offline controls for the cognition re-run kit (TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK).

impl-2's ``corpus_test_tally_spy`` is not on this branch (the launcher takes it by ``git show`` from 600a5580e), so a minimal stand-in module with the same
``Capture`` / ``TESTS`` surface is put in ``sys.modules`` first. Nothing here runs the engine.
"""
from __future__ import annotations

import importlib
import json
import sys
import types
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

KIT = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure"


class _StandInCapture:
    def __init__(self) -> None:
        self.reports: list = []
        self.run_dirs: list = []

    def wrap_build_hub(self, real: Any) -> Any:
        return real


@pytest.fixture
def rerun(monkeypatch: pytest.MonkeyPatch) -> Any:
    stand_in = types.ModuleType("corpus_test_tally_spy")
    stand_in.Capture = _StandInCapture
    stand_in.TESTS = {"GF123": ("test_x", "x")}
    monkeypatch.setitem(sys.modules, "corpus_test_tally_spy", stand_in)
    monkeypatch.syspath_prepend(str(KIT))
    monkeypatch.delitem(sys.modules, "cognition_rerun_tally_spy", raising=False)
    return importlib.import_module("cognition_rerun_tally_spy")


class _Record:
    def __init__(self, pillar: str, tags: tuple) -> None:
        self.pillar = types.SimpleNamespace(value=pillar)
        self.tags = tags


def test_the_three_cognition_tests_name_real_functions_of_the_corpus_test_module(rerun: Any) -> None:
    source = (KIT.parents[1] / "tests" / "unit" / "worldassembly" / "test_corpus_diversity.py").read_text(encoding="utf-8")
    for func, _run_key in rerun.COGNITION_TESTS.values():
        assert f"def {func}(" in source


def test_the_tag_capture_counts_every_persisted_record_and_passes_it_on(rerun: Any) -> None:
    written: list = []
    persistence = types.SimpleNamespace(write=written.append)
    hub = types.SimpleNamespace(_persistence=persistence)
    capture = rerun.TagCapture()
    build_hub = capture.wrap_build_hub(lambda *a, **k: (hub, persistence))
    hub_out, _ = build_hub()
    for rec in (_Record("COGNITION", ("acted_against_top_danger",)), _Record("COGNITION", ("belief_active",)), _Record("AGENCY", ("action_taken",))):
        hub_out._persistence.write(rec)
    assert len(written) == 3
    assert capture.records == Counter({"COGNITION": 2, "AGENCY": 1})
    assert capture.tags["COGNITION"] == Counter({"acted_against_top_danger": 1, "belief_active": 1})


@pytest.mark.parametrize(("persisted", "problems"), [(4, 0), (3, 1)])
def test_the_record_control_fails_when_persisted_records_differ_from_event_count(rerun: Any, persisted: int, problems: int) -> None:
    capture = rerun.TagCapture()
    capture.reports.append({"tick": 500, "pillars": {"COGNITION": {"event_count": 4}}})
    capture.records["COGNITION"] = persisted
    assert len(rerun.record_controls(capture)) == problems


def _arm(tmp_path: Path, test: str, arm: str, **over: Any) -> None:
    doc = {"verdict": "FAIL", "verdict_detail": "x", "anchors": {"COGNITION": {"status": "no-data"}}, "positive_control": "PASS", "problems": [],
           "record_control": "PASS", "record_control_problems": [], "event_histogram": {"decision_divergence_detected": 3},
           "tag_counts": {"COGNITION": {"acted_against_top_danger": 3}},
           "reports": [{"pillars": {"COGNITION": {"grade": "D", "status": "ok", "normalized_score": -0.1, "raw_score": -6.0, "event_count": 3}}}]}
    doc.update(over)
    (tmp_path / f"{test}_{arm}").mkdir()
    (tmp_path / f"{test}_{arm}" / "corpus_tally.json").write_text(json.dumps(doc), encoding="utf-8")


def test_the_summary_labels_missing_and_void_arms_and_reports_the_counts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(KIT))
    summary = importlib.import_module("cognition_rerun_summary")
    _arm(tmp_path, "SR500", "before")
    _arm(tmp_path, "SR500", "after", record_control="FAIL", record_control_problems=["COGNITION: 2 record(s) persisted != event_count 3"])
    text = summary.report(str(tmp_path))
    assert "| SR500 | before | OK | FAIL | D / ok norm=-0.1 raw=-6.0 events=3 | no-data | 3 | 3 | 0 |" in text
    assert "| SR500 | after | VOID: COGNITION: 2 record(s) persisted != event_count 3 |" in text
    assert "| SR1000 | before | MISSING |" in text
    assert "anchor is proposed" in text
