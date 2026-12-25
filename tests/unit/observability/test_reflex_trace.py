"""
tests/unit/observability/test_reflex_trace.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED: the typed reflex record, the writer's second record type,
the OBS_REFLEX_TRACE flag, the per-record-type flag split and the Kernel start hook.
"""
from __future__ import annotations

import json
import os
import tempfile

import pytest

from src.core.active_goal_choice_trace import get_active_goal_choice_writer, set_active_goal_choice_writer
from src.core.reflex_id import REFLEX_CLASS, PreemptedGoal, ReflexClass, ReflexId, ReflexInput
from src.observability.cognition.decision_trace_writer import start_goal_choice_trace, stop_goal_choice_trace
from src.observability.cognition.goal_choice_trace_writer import (
    REFLEX_FILE_NAME,
    REFLEX_SUMMARY_FILE_NAME,
    SUMMARY_FILE_NAME,
    TRACE_FILE_NAME,
    GoalChoiceTraceWriter,
)
from src.observability.cognition.reflex_trace import build_reflex_record
from src.observability.config import ObservabilityConfig, ObservabilityMode

REFLEX_FLAG = "OBS_REFLEX_TRACE"
GOAL_FLAG = "OBS_GOAL_CHOICE_TRACE"


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for flag in (REFLEX_FLAG, GOAL_FLAG):
        for prefix in ("", "SIM_", "RPG_"):
            monkeypatch.delenv(prefix + flag, raising=False)
    ObservabilityConfig.clear_all_overrides()
    set_active_goal_choice_writer(None)
    yield
    ObservabilityConfig.clear_all_overrides()
    set_active_goal_choice_writer(None)


def test_every_reflex_id_has_a_class():
    assert set(REFLEX_CLASS) == set(ReflexId)
    assert all(isinstance(c, ReflexClass) for c in REFLEX_CLASS.values())


def test_record_takes_tuples_or_inputs_and_rounds_floats():
    record = build_reflex_record(7, 3, ReflexId.REST_IN_PLACE, (ReflexInput("sleep_debt", 31.123456, 20.0, ">="), ReflexInput("in_danger", False)), PreemptedGoal("fatigue", "p1"))
    d = record.to_dict()
    assert d["reflex"] == "REST_IN_PLACE" and d["reflex_class"] == "survival_override"
    assert d["tick"] == 7 and d["entity_id"] == 3 and d["schema_version"] == 1
    assert d["inputs"][0] == {"name": "sleep_debt", "value": 31.1235, "threshold": 20.0, "op": ">="}
    assert d["inputs"][1] == {"name": "in_danger", "value": False, "threshold": None, "op": None}
    assert d["preempted_goal"] == {"kind": "fatigue", "project_id": "p1"}


def test_preempted_goal_is_null_without_a_project():
    assert build_reflex_record(1, 1, ReflexId.COLLAPSE, ()).to_dict()["preempted_goal"] is None


@pytest.mark.parametrize("mode", list(ObservabilityMode))
def test_flag_is_off_in_every_mode(mode):
    ObservabilityConfig.set_override_mode(mode)  # src/observability/config.py:187
    assert ObservabilityConfig.is_reflex_trace_enabled() is False


def test_flag_turns_on_by_env_and_override(monkeypatch):
    monkeypatch.setenv(REFLEX_FLAG, "1")
    assert ObservabilityConfig.is_reflex_trace_enabled() is True
    monkeypatch.delenv(REFLEX_FLAG)
    ObservabilityConfig.set_flag_override(REFLEX_FLAG, True)
    assert ObservabilityConfig.is_reflex_trace_enabled() is True
    assert ObservabilityConfig.is_goal_choice_trace_enabled() is False  # a separate flag


def test_writer_writes_sorted_lines_and_a_summary_with_its_own_counts():
    with tempfile.TemporaryDirectory() as run_dir:
        writer = GoalChoiceTraceWriter(run_dir=run_dir, goal_enabled=False, reflex_enabled=True)
        writer.write_reflex(5, 2, ReflexId.FLEE_THREAT, (ReflexInput("danger", 90.0),))
        writer.write_reflex(5, 3, ReflexId.KITING, ())
        writer.close()
        lines = [json.loads(x) for x in open(os.path.join(run_dir, REFLEX_FILE_NAME), encoding="utf-8")]
        assert [r["reflex"] for r in lines] == ["FLEE_THREAT", "KITING"]
        summary = json.load(open(os.path.join(run_dir, REFLEX_SUMMARY_FILE_NAME), encoding="utf-8"))
        assert summary["records_written"] == 2 and summary["records_dropped"] == 0
        assert summary["reflexes_seen"] == ["FLEE_THREAT", "KITING"]
        assert not os.path.exists(os.path.join(run_dir, TRACE_FILE_NAME))  # goal records off: no goal file, no goal summary
        assert not os.path.exists(os.path.join(run_dir, SUMMARY_FILE_NAME))


def test_a_comparison_goes_into_the_reflex_file_marked_and_names_no_reflex():
    row = {"tick": 5, "entity_id": 2, "danger": 0.0, "threats": [], "proposals": [], "winner": None}
    with tempfile.TemporaryDirectory() as run_dir:
        writer = GoalChoiceTraceWriter(run_dir=run_dir, goal_enabled=False, reflex_enabled=True)
        writer.write_comparison(row)
        writer.close()
        (line,) = open(os.path.join(run_dir, REFLEX_FILE_NAME), encoding="utf-8")
        assert json.loads(line) == {**row, "record": "comparison", "schema_version": 1}
        summary = json.load(open(os.path.join(run_dir, REFLEX_SUMMARY_FILE_NAME), encoding="utf-8"))
        assert summary["records_written"] == 1 and summary["reflexes_seen"] == []


def test_each_record_type_needs_its_own_flag():
    with tempfile.TemporaryDirectory() as run_dir:
        writer = GoalChoiceTraceWriter(run_dir=run_dir, goal_enabled=True, reflex_enabled=False)
        writer.write_reflex(1, 1, ReflexId.COLLAPSE, ())
        writer.close()
        assert not os.path.exists(os.path.join(run_dir, REFLEX_FILE_NAME))
        assert not os.path.exists(os.path.join(run_dir, REFLEX_SUMMARY_FILE_NAME))


def test_overflow_is_counted_in_the_reflex_summary_and_the_file_stays_valid_jsonl():
    with tempfile.TemporaryDirectory() as run_dir:
        writer = GoalChoiceTraceWriter(run_dir=run_dir, max_queue_size=1, goal_enabled=False, reflex_enabled=True)
        for tick in range(2000):
            writer.write_reflex(tick, 1, ReflexId.PURSUIT, ())
        writer.close()
        summary = json.load(open(os.path.join(run_dir, REFLEX_SUMMARY_FILE_NAME), encoding="utf-8"))
        assert summary["records_dropped"] > 0
        assert summary["records_written"] + summary["records_dropped"] == 2000
        for line in open(os.path.join(run_dir, REFLEX_FILE_NAME), encoding="utf-8"):
            json.loads(line)


def test_write_reflex_never_raises_into_the_caller():
    with tempfile.TemporaryDirectory() as run_dir:
        writer = GoalChoiceTraceWriter(run_dir=run_dir, goal_enabled=False, reflex_enabled=True)
        writer.write_reflex(1, 1, "not a reflex id", object())  # type: ignore[arg-type]
        writer.close()


def test_start_hook_builds_a_writer_when_either_flag_is_on():
    with tempfile.TemporaryDirectory() as run_dir:
        assert start_goal_choice_trace(run_dir) is None and get_active_goal_choice_writer() is None
        ObservabilityConfig.set_flag_override(REFLEX_FLAG, True)
        writer = start_goal_choice_trace(run_dir)
        assert writer is not None and get_active_goal_choice_writer() is writer
        assert stop_goal_choice_trace(writer) == 1 and get_active_goal_choice_writer() is None
