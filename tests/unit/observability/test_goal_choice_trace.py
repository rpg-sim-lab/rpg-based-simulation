"""
tests/unit/observability/test_goal_choice_trace.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP: the typed record, the writer, the flag and the hook helper.
Test plan ids T1, T2, T3, T4 (flag part), T6.
"""
from __future__ import annotations

import json
import os
import tempfile

import pytest

from src.ai.goals.base import GoalScore
from src.core.active_goal_choice_trace import (
    NotTaken,
    get_active_goal_choice_writer,
    set_active_goal_choice_writer,
)
from src.core.strategic import GoalKind
from src.observability.cognition.goal_choice_trace import (
    GoalChoiceOutcome,
    build_record,
)
from src.observability.cognition.goal_choice_trace_writer import (
    SUMMARY_FILE_NAME,
    TRACE_FILE_NAME,
    GoalChoiceTraceWriter,
)
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.systems.strategic_systems import intelligence

FLAG = "OBS_GOAL_CHOICE_TRACE"
FLOOR = 20.0


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for prefix in ("", "SIM_", "RPG_"):
        monkeypatch.delenv(prefix + FLAG, raising=False)
    ObservabilityConfig.clear_all_overrides()
    set_active_goal_choice_writer(None)
    yield
    ObservabilityConfig.clear_all_overrides()
    set_active_goal_choice_writer(None)


def _competition():
    """base scores (the scorers' own utilities) and the final list in the competition's order, hunger winning."""
    base = [
        GoalScore(kind=GoalKind.HUNGER, utility=50.0, target_id="inn"),
        GoalScore(kind=GoalKind.FATIGUE, utility=60.0, target_pos=(1.0, 2.0)),
        GoalScore(kind=GoalKind.GUILD, utility=30.0),
        GoalScore(kind=GoalKind.SOCIAL, utility=10.0, target_id="x"),
        GoalScore(kind=GoalKind.TOWN_RETURN, utility=0.0),
    ]
    final = [
        GoalScore(kind=GoalKind.HUNGER, utility=80.0, target_id="inn"),
        GoalScore(kind=GoalKind.FATIGUE, utility=60.0, target_pos=(1.0, 2.0)),
        GoalScore(kind=GoalKind.GUILD, utility=30.0),
        GoalScore(kind=GoalKind.SOCIAL, utility=10.0, target_id="x"),
        GoalScore(kind=GoalKind.TOWN_RETURN, utility=0.0),
    ]
    return base, final


# --- T1 -----------------------------------------------------------------------------------------------------------------------------

def test_record_lists_positive_candidates_in_order_with_outcomes():
    base, final = _competition()
    record = build_record(7, 12, (base, final), final[0])
    d = record.to_dict()

    assert (d["tick"], d["entity_id"], d["floor"], d["schema_version"]) == (12, 7, 20.0, 1)
    assert [c["kind"] for c in d["candidates"]] == ["hunger", "fatigue", "guild", "social"]
    assert [c["rank"] for c in d["candidates"]] == [1, 2, 3, 4]
    assert [c["outcome"] for c in d["candidates"]] == ["winner", "lower_rank", "no_target", "below_floor"]
    assert d["n_nonpositive_utility"] == 1
    assert d["winner"]["kind"] == "hunger" and d["winner"]["utility"] == 80.0
    assert d["candidates"][1]["has_position"] is True and d["candidates"][1]["target_id"] is None
    assert d["candidates"][0]["target_id"] == "inn" and d["candidates"][0]["has_position"] is False
    json.dumps(d, sort_keys=True)  # serialisable


def test_base_utility_is_the_scorers_own_value_before_the_passes():
    base, final = _competition()
    d = build_record(1, 1, (base, final), final[0]).to_dict()
    assert [c["base_utility"] for c in d["candidates"]] == [50.0, 60.0, 30.0, 10.0]
    assert d["candidates"][0]["utility"] == 80.0  # the passes lifted hunger


# --- T2 -----------------------------------------------------------------------------------------------------------------------------

def test_no_winner_when_nothing_clears_the_floor_or_has_a_target():
    final = [GoalScore(kind=GoalKind.SOCIAL, utility=10.0, target_id="x"), GoalScore(kind=GoalKind.GUILD, utility=30.0)]
    d = build_record(1, 3, (final, final), None).to_dict()
    assert d["winner"] is None
    assert [c["outcome"] for c in d["candidates"]] == ["below_floor", "no_target"]


def test_record_with_no_scores_is_empty_but_valid():
    d = build_record(1, 3, ([], []), None).to_dict()
    assert d["winner"] is None and d["candidates"] == [] and d["n_nonpositive_utility"] == 0


# --- T3 -----------------------------------------------------------------------------------------------------------------------------

def test_base_utility_is_none_without_a_one_to_one_match_and_committed_intention_is_flagged():
    base = [
        GoalScore(kind=GoalKind.HUNGER, utility=40.0, target_id="a"),
        GoalScore(kind=GoalKind.HUNGER, utility=45.0, target_id="b"),  # a second hunger score: no 1:1 match
        GoalScore(kind=GoalKind.GUILD, utility=35.0, target_id="g"),
        GoalScore(kind=GoalKind.RECOVER, utility=90.0, target_id="r", metadata={"committed_intention_id": "ci1"}),
    ]
    final = [base[3], base[1], base[0], base[2]]
    d = build_record(1, 1, (base, final), final[0]).to_dict()
    rows = {(c["kind"], c["target_id"]): c for c in d["candidates"]}
    assert rows[("recover", "r")]["from_committed_intention"] is True
    assert rows[("recover", "r")]["base_utility"] is None
    assert rows[("hunger", "a")]["base_utility"] is None and rows[("hunger", "b")]["base_utility"] is None
    assert rows[("guild", "g")]["base_utility"] == 35.0
    assert rows[("recover", "r")]["outcome"] == "winner"


def test_build_record_does_not_modify_its_inputs():
    base, final = _competition()
    before = (list(base), list(final))
    build_record(1, 1, (base, final), final[0])
    assert (base, final) == before


# --- T4 (flag part) -----------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", list(ObservabilityMode))
def test_flag_is_off_in_every_mode(mode):
    ObservabilityConfig.set_override_mode(mode)
    assert ObservabilityConfig.is_goal_choice_trace_enabled() is False


@pytest.mark.parametrize("name", [FLAG, "SIM_" + FLAG, "RPG_" + FLAG])
def test_flag_turns_on_by_env_or_override(monkeypatch, name):
    monkeypatch.setenv(name, "1")
    assert ObservabilityConfig.is_goal_choice_trace_enabled() is True


def test_flag_turns_on_by_programmatic_override():
    ObservabilityConfig.set_flag_override(FLAG, True)
    assert ObservabilityConfig.is_goal_choice_trace_enabled() is True


def test_a_left_out_candidate_over_the_floor_with_a_target_reads_no_free_place():
    base, final = _competition()
    left_out = [s for s in final if s is not final[-1]]
    plain = {c.rank: c.outcome for c in build_record(1, 1, (base, final), None).candidates}
    for row in build_record(1, 1, (base, final), None, NotTaken(left_out)).candidates:
        expected = plain[row.rank]
        if expected is GoalChoiceOutcome.LOWER_RANK and final[row.rank - 1] in left_out:
            expected = GoalChoiceOutcome.NO_FREE_PLACE
        assert row.outcome is expected
    assert GoalChoiceOutcome.NO_FREE_PLACE in {c.outcome for c in build_record(1, 1, (base, final), None, NotTaken(final)).candidates}


# --- the hook helper ----------------------------------------------------------------------------------------------------------------

def test_hook_helper_does_nothing_with_an_empty_slot():
    assert get_active_goal_choice_writer() is None
    intelligence._trace_goal_choice(1, 1, (object(), object()), object())  # would raise if it touched its arguments


def test_hook_helper_hands_the_competition_and_the_competitions_floor_to_the_writer():
    calls = []

    class _Fake:
        def write_competition(self, *args):
            calls.append(args)

    set_active_goal_choice_writer(_Fake())
    base, final = _competition()
    intelligence._trace_goal_choice(5, 9, (base, final), final[0])
    assert calls == [(5, 9, (base, final), final[0], NotTaken())]
    assert intelligence.TIER5_WINNER_UTILITY_FLOOR == 20.0 == FLOOR


# --- writer -------------------------------------------------------------------------------------------------------------------------

def _read_lines(run_dir):
    with open(os.path.join(run_dir, TRACE_FILE_NAME), encoding="utf-8") as fh:
        return [json.loads(line) for line in fh.read().splitlines()]


def test_writer_writes_one_sorted_line_per_competition_and_a_summary():
    base, final = _competition()
    with tempfile.TemporaryDirectory() as run_dir:
        writer = GoalChoiceTraceWriter(run_dir=run_dir)
        for tick in (1, 1, 2):
            writer.write_competition(tick, tick, (base, final), final[0])
        writer.close()
        writer.close()  # idempotent

        raw = open(os.path.join(run_dir, TRACE_FILE_NAME), encoding="utf-8").read().splitlines()
        assert len(raw) == 3
        assert raw[0] == json.dumps(json.loads(raw[0]), sort_keys=True)  # keys sorted
        assert [json.loads(r)["tick"] for r in raw] == [1, 1, 2]
        summary = json.load(open(os.path.join(run_dir, SUMMARY_FILE_NAME), encoding="utf-8"))
        assert summary["records_written"] == 3 and summary["records_dropped"] == 0
        assert summary["kinds_seen"] == ["fatigue", "guild", "hunger", "social"]
        assert summary["schema_version"] == 1


def test_writer_creates_no_trace_file_without_a_competition():
    with tempfile.TemporaryDirectory() as run_dir:
        GoalChoiceTraceWriter(run_dir=run_dir).close()
        assert not os.path.exists(os.path.join(run_dir, TRACE_FILE_NAME))
        assert os.path.exists(os.path.join(run_dir, SUMMARY_FILE_NAME))


# --- T6 -----------------------------------------------------------------------------------------------------------------------------

def test_overflow_is_counted_in_the_summary_and_the_file_stays_valid_jsonl():
    base, final = _competition()
    with tempfile.TemporaryDirectory() as run_dir:
        writer = GoalChoiceTraceWriter(run_dir=run_dir, max_queue_size=1)
        writer._worker.stop()  # nothing drains while we fill the one slot
        for tick in range(3):
            writer.write_competition(1, tick, (base, final), final[0])
        writer.close()

        lines = _read_lines(run_dir)
        assert len(lines) == 1
        summary = json.load(open(os.path.join(run_dir, SUMMARY_FILE_NAME), encoding="utf-8"))
        assert summary["records_written"] == 1 and summary["records_dropped"] == 2


def test_write_competition_never_raises_into_the_caller():
    with tempfile.TemporaryDirectory() as run_dir:
        writer = GoalChoiceTraceWriter(run_dir=run_dir)
        writer.write_competition(1, 1, None, None)  # malformed inputs
        writer.close()
