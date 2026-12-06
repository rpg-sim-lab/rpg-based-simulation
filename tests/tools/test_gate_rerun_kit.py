"""Offline controls for the gate re-run kit (TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD).

impl-2's ``corpus_test_tally_spy`` is not on this branch (the launcher takes it by ``git show`` from 4f6acf795), so a minimal stand-in module with the same ``TESTS`` surface is put
in ``sys.modules`` first. Nothing here runs the engine.
"""
from __future__ import annotations

import importlib
import json
import re
import sys
import types
from pathlib import Path
from typing import Any

import pytest

KIT = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure"
CORPUS_TEST = Path(__file__).resolve().parents[1] / "unit" / "worldassembly" / "test_corpus_diversity.py"
LAUNCHER = KIT / "gate_rerun_launch.sh"


@pytest.fixture
def spy_module(monkeypatch: pytest.MonkeyPatch) -> Any:
    stand_in = types.ModuleType("corpus_test_tally_spy")
    stand_in.TESTS = {}
    monkeypatch.setitem(sys.modules, "corpus_test_tally_spy", stand_in)
    monkeypatch.syspath_prepend(str(KIT))
    monkeypatch.delitem(sys.modules, "gate_rerun_spy", raising=False)
    return importlib.import_module("gate_rerun_spy")


@pytest.fixture
def summary(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.syspath_prepend(str(KIT))
    return importlib.import_module("gate_rerun_summary")


def _launcher_list(name: str) -> list[str]:
    match = re.search(rf'^{name}="([^"]*)"', LAUNCHER.read_text(encoding="utf-8"), re.M)
    assert match is not None, name
    return match.group(1).split()


def test_every_added_test_and_the_population_test_name_real_functions_of_the_corpus_test_module(spy_module: Any) -> None:
    source = CORPUS_TEST.read_text(encoding="utf-8")
    for func, run_key in spy_module.GRADE_TESTS.values():
        assert f"def {func}(" in source
        assert run_key  # the anchor key the spy reads
    assert f"def {spy_module.POP_FUNC}(" in source


def test_the_in_test_population_constants_are_the_ones_the_wrapper_reports(spy_module: Any) -> None:
    source = CORPUS_TEST.read_text(encoding="utf-8")
    assert f"early_checkpoints = {spy_module.EARLY}" in source
    assert f"tick_900_floor_fraction = {spy_module.FLOORS['tick_900_fraction']}" in source
    assert f"tick_1000_floor_fraction = {spy_module.FLOORS['tick_1000_fraction']}" in source
    assert "floor = 0.6 * starting" in source
    assert f"n_trials = {spy_module.N_TRIALS}" in source[source.index(spy_module.POP_FUNC):]


def test_the_margins_are_the_alive_count_minus_each_floor(spy_module: Any) -> None:
    alive = {"100": 40, "300": 38, "500": 36, "700": 30, "800": 28, "900": 20, "1000": 10}
    trials = [{"starting": 44, "ticks_run": 1000, "alive": alive}] * 3
    out = spy_module.margins(trials)
    assert out["per_trial_early"][0] == {"100": 13.6, "300": 11.6, "500": 9.6, "700": 3.6, "800": 1.6}
    assert out["tick_900"] == {"mean_alive": 20.0, "floor": 15.4, "margin": 4.6}
    assert out["tick_1000"] == {"mean_alive": 10.0, "floor": 3.52, "margin": 6.48}
    assert out["min_alive_1000"] == 10


def test_a_run_that_stopped_early_has_no_averaged_margins(spy_module: Any) -> None:
    out = spy_module.margins([{"starting": 44, "ticks_run": 300, "alive": {"100": 40, "300": 20}}])
    assert out["tick_900"] is None and out["tick_1000"] is None and out["min_alive_1000"] is None


def test_the_launcher_arms_are_the_eleven_grade_tests_with_five_reused_from_r5(summary: Any) -> None:
    after, before = _launcher_list("AFTER_TESTS"), _launcher_list("BEFORE_TESTS")
    assert sorted(after) == sorted(summary.GRADE_LABELS) and len(after) == 11
    assert set(before) <= set(after)
    assert sorted(set(after) - set(before)) == sorted(summary.REUSED_DIRS)   # exactly the arms r5 measured are the ones not re-run before
    assert len(before) == 6


def _arm(path: Path, label: str, arm: str, **over: Any) -> None:
    doc = {"verdict": "FAIL", "verdict_detail": "x", "anchors": {"SOCIAL": {"grade": "A"}}, "positive_control": "PASS", "problems": [],
           "reports": [{"pillars": {"SOCIAL": {"grade": "B", "normalized_score": 1.5, "event_count": 9}}}]}
    doc.update(over)
    (path / f"{label}_{arm}").mkdir()
    (path / f"{label}_{arm}" / "corpus_tally.json").write_text(json.dumps(doc), encoding="utf-8")


def test_the_summary_labels_void_missing_and_reused_arms(tmp_path: Path, summary: Any) -> None:
    out, r5 = tmp_path / "out", tmp_path / "r5"
    out.mkdir()
    r5.mkdir()
    _arm(out, "FLW42", "before")
    _arm(out, "FLW42", "after", positive_control="FAIL", problems=["1 tree path(s) changed by the run"])
    _arm(out, "FE42", "after")
    (r5 / "FE42_T").mkdir()
    (r5 / "FE42_T" / "corpus_tally.json").write_text(json.dumps({"verdict": "PASS", "positive_control": "PASS", "problems": [],
                                                                "reports": [{"pillars": {"SOCIAL": {"grade": "S", "normalized_score": 72.0, "event_count": 3851}}}]}), encoding="utf-8")
    text = summary.report(str(out), str(r5))
    assert "- before: OK (reused from r5); test verdict PASS" in text      # FE42 reads r5's FE42_T
    assert "- after: VOID: 1 tree path(s) changed by the run" in text      # FLW42 after
    assert "- before: MISSING" in text                                      # FE123 before has no arm
    assert "POP after: MISSING" in text
    assert "No anchor is proposed" in text


def test_the_summary_reports_population_floors_and_not_a_delta(tmp_path: Path, summary: Any) -> None:
    pop = {"verdict": "PASS", "positive_control": "PASS", "problems": [], "elapsed_s": 5.0, "hooks": {"kernels_built": 3}, "in_test_constants": {"n_trials": 3},
           "trials": [{"starting": 44, "ticks_run": 1000, "alive": {"100": 40}}], "margins": {"per_trial_early": [{"100": 13.6}], "tick_900": {"margin": 4.6}, "tick_1000": {"margin": 6.5}, "min_alive_1000": 10}}
    (tmp_path / "POP_after").mkdir()
    (tmp_path / "POP_after" / "corpus_tally.json").write_text(json.dumps(pop), encoding="utf-8")
    text = summary.report(str(tmp_path), None)
    assert "Population test (floors only, not a delta)" in text and "POP after: OK; the test's own verdict PASS" in text
    assert "{'100': 13.6}" in text and "'margin': 4.6" in text
