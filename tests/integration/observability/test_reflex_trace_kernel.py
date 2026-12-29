"""
tests/integration/observability/test_reflex_trace_kernel.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED: real Kernel runs of a fighting scene (a fighter engaged with a hostile).

The twin is the acceptance test of "report-only": with OBS_REFLEX_TRACE on, every tick's canonical state hash equals the same run with it off.
"""
from __future__ import annotations

import json
import os

import pytest

from src.config.profiles import PROD_SMALL
from src.core.active_goal_choice_trace import get_active_goal_choice_writer
from src.core.reflex_id import REFLEX_CLASS, ReflexId
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED, compile_world, empty_inventories
from tests.mechanic_scenarios.test_conflict04_fighter_holds_between_blows import ADJ, NON_CAUTIOUS, WORLD_ID, _stage
from tests.named_run_dirs import remove_run_dir

# The scene is the CONFLICT-04 arena: a non-cautious fighter beside an engaged hostile with a full bar. It strikes: ATTACK_ENGAGE fires and the
# comparison is recorded. The one-hero scenario of the goal-choice twin reaches no tactical pass (it wrote 0 records on the 2ccc4f02 run).
TICKS = 12
NAMED_REFLEX = ReflexId.ATTACK_ENGAGE

REFLEX_FLAG = "OBS_REFLEX_TRACE"
GOAL_FLAG = "OBS_GOAL_CHOICE_TRACE"


@pytest.fixture
def run_ids(request):
    """Run ids private to ONE test (the integration lane runs tests of a module in parallel workers in one data/runs)."""
    return tuple(f"test_reflex_trace_kernel_{request.node.name}_{name}" for name in ("off_a", "off_b", "on_a", "on_b"))


@pytest.fixture(autouse=True)
def _clean(monkeypatch, run_ids):
    for flag in (REFLEX_FLAG, GOAL_FLAG):
        for prefix in ("", "SIM_", "RPG_"):
            monkeypatch.delenv(prefix + flag, raising=False)
    ObservabilityConfig.clear_all_overrides()
    ObservabilityConfig.set_override_mode(ObservabilityMode.LIGHT)
    for run_id in run_ids:
        remove_run_dir(run_id)
    yield
    ObservabilityConfig.clear_all_overrides()
    for run_id in run_ids:
        remove_run_dir(run_id)


def _strike_scene():
    return _stage(empty_inventories(compile_world(WORLD_ID)), h_pos=ADJ, need_profile=NON_CAUTIOUS, readiness=100.0)


def _run(run_id: str, trace: bool):
    """Run TICKS ticks; return (per-tick state hashes, reflex lines, reflex summary, facts)."""
    ObservabilityConfig.set_flag_override(REFLEX_FLAG, True if trace else None)
    kernel = Kernel(
        profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=_strike_scene(), rng=DeterministicRNG(DEFAULT_SEED), run_id=run_id,
        flags={**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor(),
    )
    hashes = []
    writer = kernel._goal_choice_trace_writer
    slot_during_run = get_active_goal_choice_writer()
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            hashes.append(CanonicalStateHasher.get_hash(kernel._state))
    finally:
        kernel.shutdown()
    run_dir = os.path.join("data", "runs", run_id)
    lines, summary = [], None
    path, summary_path = os.path.join(run_dir, "reflex_trace.jsonl"), os.path.join(run_dir, "reflex_trace_summary.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    if os.path.exists(summary_path):
        with open(summary_path, encoding="utf-8") as fh:
            summary = json.load(fh)
    return hashes, lines, summary, {"writer": writer, "slot_during_run": slot_during_run, "run_dir": run_dir}


def test_flag_off_creates_no_writer_and_no_reflex_file(run_ids):
    hashes, lines, summary, facts = _run(run_ids[0], trace=False)
    assert facts["writer"] is None and facts["slot_during_run"] is None
    assert lines == [] and summary is None
    assert not os.path.exists(os.path.join(facts["run_dir"], "reflex_trace.jsonl"))
    assert len(hashes) == TICKS


def test_flag_on_writes_valid_typed_records_a_summary_and_clears_the_slot(run_ids):
    _, lines, summary, facts = _run(run_ids[2], trace=True)
    assert facts["writer"] is not None and facts["slot_during_run"] is facts["writer"]
    assert get_active_goal_choice_writer() is None
    assert not os.path.exists(os.path.join(facts["run_dir"], "goal_choice_trace.jsonl"))  # the goal flag is off: no goal records ride along
    assert lines, "the scenario must fire at least one reflex to prove anything"
    records = [json.loads(line) for line in lines]
    comparisons = [r for r in records if r.get("record") == "comparison"]
    reflexes = [r for r in records if "record" not in r]
    assert NAMED_REFLEX.value in {r["reflex"] for r in reflexes}, "the strike was not recorded"
    assert any(r["winner"] == "STRIKE" for r in comparisons), "no comparison recorded the strike"
    assert all(r["schema_version"] == 1 for r in records)
    known = {r.value for r in ReflexId}
    for record in reflexes:
        assert record["reflex"] in known
        assert record["reflex_class"] == REFLEX_CLASS[ReflexId(record["reflex"])].value
        assert isinstance(record["inputs"], list)
    assert summary["records_written"] == len(lines) and summary["records_dropped"] == 0
    assert set(summary["reflexes_seen"]) <= known


def test_twin_trace_on_and_off_give_equal_state_hashes_every_tick(run_ids):
    off_a, *_ = _run(run_ids[0], trace=False)
    off_b, *_ = _run(run_ids[1], trace=False)
    assert off_a == off_b, "the scenario itself is not deterministic across two runs; the twin cannot say anything"
    on_a, lines, _, _ = _run(run_ids[2], trace=True)
    assert lines, "the trace must have been written for the twin to mean anything"
    assert on_a == off_a, "turning the reflex trace on changed the simulation"


def test_the_trace_is_the_same_set_across_two_seeded_runs(run_ids):
    _, lines_a, summary_a, _ = _run(run_ids[2], trace=True)
    _, lines_b, summary_b, _ = _run(run_ids[3], trace=True)
    assert lines_a, "the trace must be non-empty for this test to prove anything"

    def key(line: str):
        r = json.loads(line)
        return (r["tick"], r["entity_id"], r.get("reflex", ""), line)

    assert sorted(map(key, lines_a)) == sorted(map(key, lines_b))  # file order is not guaranteed under workers; the join key is (tick, entity_id, reflex)
    assert summary_a["records_dropped"] == 0 and summary_b["records_dropped"] == 0
