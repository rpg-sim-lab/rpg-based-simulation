"""
tests/integration/observability/test_goal_choice_trace_kernel.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP, test plan T4, T5, T8, T9 (small scenario), T11.

Real Kernel runs of the same seeded scenario the decision-trace determinism test uses. The twin (T9) is the acceptance test of the
"report-only" claim: with the trace on, every tick's canonical state hash equals the same run with the trace off.
"""
from __future__ import annotations

import json
import os

import pytest

from src.engine.checkpoint import CanonicalStateHasher
from src.engine.kernel import Kernel
from src.core.active_goal_choice_trace import get_active_goal_choice_writer
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.platform.rng import DeterministicRNG
from tests.integration.observability.test_decision_trace_determinism import SEED, TICKS, _build_profile, _build_state
from tests.named_run_dirs import remove_run_dir

FLAG = "OBS_GOAL_CHOICE_TRACE"


@pytest.fixture
def run_ids(request):
    """Four run ids private to ONE test. CI runs the integration lane with `-n auto --dist loadgroup`, so tests of this module run in
    parallel workers in one `data/runs`; ids shared across tests (and a fixture that removed all of them) deleted a sibling's live run
    directory and its manifest ("Manifest not found for run_id")."""
    return tuple(f"test_goal_choice_trace_kernel_{request.node.name}_{name}" for name in ("off_a", "off_b", "on_a", "on_b"))


@pytest.fixture(autouse=True)
def _clean(monkeypatch, run_ids):
    for prefix in ("", "SIM_", "RPG_"):
        monkeypatch.delenv(prefix + FLAG, raising=False)
    ObservabilityConfig.clear_all_overrides()
    ObservabilityConfig.set_override_mode(ObservabilityMode.LIGHT)
    for run_id in run_ids:
        remove_run_dir(run_id)
    yield
    ObservabilityConfig.clear_all_overrides()
    for run_id in run_ids:
        remove_run_dir(run_id)


def _run(run_id: str, trace: bool):
    """Run TICKS ticks; return (per-tick state hashes, trace lines, summary, run_dir facts)."""
    ObservabilityConfig.set_flag_override(FLAG, True if trace else None)
    kernel = Kernel(
        profile=_build_profile(), state=_build_state(), rng=DeterministicRNG(SEED), run_id=run_id,
        flags={"no_frame_pacing": True, "audit_mode": True},
    )
    hashes = []
    writer = kernel._goal_choice_trace_writer
    slot_during_run = get_active_goal_choice_writer()
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            hashes.append(CanonicalStateHasher.get_hash(kernel._state))
        trace_path = writer._path if writer is not None else None
        summary_path = writer._summary_path if writer is not None else None
        dropped = writer._queue.dropped_count if writer is not None else None
        workers_started = kernel._workers_started
    finally:
        kernel.shutdown()
        report = kernel.shutdown_report()
    lines, summary = [], None
    if trace_path and os.path.exists(trace_path):
        with open(trace_path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    if summary_path and os.path.exists(summary_path):
        with open(summary_path, encoding="utf-8") as fh:
            summary = json.load(fh)
    return hashes, lines, summary, {
        "writer": writer, "slot_during_run": slot_during_run, "slot_after_shutdown": get_active_goal_choice_writer(),
        "dropped": dropped, "trace_path": trace_path, "workers_started": workers_started, "shutdown_report": report,
    }


# --- T4 -----------------------------------------------------------------------------------------------------------------------------

def test_flag_off_creates_no_writer_no_file_and_leaves_the_slot_empty(run_ids):
    hashes, lines, summary, facts = _run(run_ids[0], trace=False)
    assert facts["writer"] is None
    assert facts["slot_during_run"] is None
    assert facts["workers_started"] == 2  # unchanged: event recorder + decision trace
    assert lines == [] and summary is None
    run_dir = os.path.join("data", "runs", run_ids[0])
    assert not os.path.exists(os.path.join(run_dir, "goal_choice_trace.jsonl"))
    assert not os.path.exists(os.path.join(run_dir, "goal_choice_trace_summary.json"))
    assert len(hashes) == TICKS


# --- T5 + T8 ------------------------------------------------------------------------------------------------------------------------

def test_flag_on_writes_one_valid_record_per_competition_and_clears_the_slot(run_ids):
    hashes, lines, summary, facts = _run(run_ids[2], trace=True)
    assert facts["writer"] is not None and facts["slot_during_run"] is facts["writer"]
    assert facts["slot_after_shutdown"] is None
    # The lifecycle supervisor counts the third drain worker, and every worker it started was stopped.
    assert facts["workers_started"] == 3
    report = facts["shutdown_report"]
    assert report.workers_started == 3 and report.workers_stopped == 3

    assert lines, "the scenario must reach the goal competition at least once to prove anything"
    records = [json.loads(line) for line in lines]
    ticks = [r["tick"] for r in records]
    assert ticks == sorted(ticks)
    for r in records:
        assert r["schema_version"] == 1 and r["floor"] == 20.0
        assert [c["rank"] for c in r["candidates"]] == sorted(c["rank"] for c in r["candidates"])
        winners = [c for c in r["candidates"] if c["outcome"] == "winner"]
        if r["winner"] is None:
            assert winners == []
        else:
            assert winners == [r["winner"]]
            assert r["winner"]["utility"] >= 20.0
        utilities = [c["utility"] for c in r["candidates"]]
        assert utilities == sorted(utilities, reverse=True)

    assert summary["records_written"] == len(lines)
    assert summary["records_dropped"] == 0 and facts["dropped"] == 0

    # T8: one competition per (entity, tick). If the strategic phase and the tick pass both evaluated a body in one tick this fails,
    # and the plan says to add a call_site field or de-duplicate.
    keys = [(r["entity_id"], r["tick"]) for r in records]
    assert len(keys) == len(set(keys)), "an entity was evaluated twice in one tick"


# --- T9 -----------------------------------------------------------------------------------------------------------------------------

def test_twin_trace_on_and_off_give_equal_state_hashes_every_tick(run_ids):
    off_a, *_ = _run(run_ids[0], trace=False)
    off_b, *_ = _run(run_ids[1], trace=False)
    assert off_a == off_b, "the scenario itself is not deterministic across two runs; the twin cannot say anything"
    on_a, lines, _, _ = _run(run_ids[2], trace=True)
    assert lines, "the trace must have been written for the twin to mean anything"
    assert on_a == off_a, "turning the goal-choice trace on changed the simulation"


# --- T11 ----------------------------------------------------------------------------------------------------------------------------

def test_trace_is_identical_across_two_seeded_runs(run_ids):
    _, lines_a, summary_a, _ = _run(run_ids[2], trace=True)
    _, lines_b, summary_b, _ = _run(run_ids[3], trace=True)
    assert lines_a, "the trace must be non-empty for this test to prove anything"
    assert lines_a == lines_b
    assert summary_a["records_dropped"] == 0 and summary_b["records_dropped"] == 0
