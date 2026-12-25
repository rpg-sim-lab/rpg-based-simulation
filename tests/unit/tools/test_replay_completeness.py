"""TCK-20261224-THE-GATE-REPORT-AND-THE-DAILY-BATCH-READ-THE-MISSING-TICKS-OF-A-REPLAY: one reason text for a replay that is not the whole run."""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest

from tools.rpg_measure.replay_reader import ReplayError, replay_incomplete
from tools.test_architecture import nightly_batch_repeat as repeat
from tools.test_architecture import rpg_gate_cognition as cog
from tools.test_architecture.rpg_gate_run import build_kernel

NOTHING_MISSING = {"ranges": [], "total": 0}
OLD = "missing ticks cannot be seen"


def _manifest(status="COMPLETED", dropped=0, evicted=0, missing=None, unwritten=()):
    return {"status": status, "metrics": {"dropped_events": dropped, "evicted_events": evicted},
            "ticks_without_replay": missing or NOTHING_MISSING, "unwritten_chunks": list(unwritten)}


@pytest.mark.parametrize("manifest, reason", [
    (_manifest(missing={"ranges": [[95, 104]], "total": 10}), "10 tick(s) have no replay (95-104)"),
    (_manifest(missing={"ranges": [[1, 1], [3, 3], [5, 5], [7, 7]], "total": 4}), "4 tick(s) have no replay (1-1, 3-3, 5-5, ...)"),
    (_manifest(unwritten=[{"id": 1}]), "1 replay chunk(s) were not written"),
    (_manifest(evicted=2), "the replay evicted 2 event(s)"),
    (_manifest(dropped=3), "the replay dropped 3 event(s)"),
    (_manifest(status="TIMEOUT"), "the replay's status is TIMEOUT"),
])
def test_each_cause_is_named_with_its_number_by_both_readers(tmp_path, manifest, reason):
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert replay_incomplete(manifest) == reason
    assert cog.replay_problem(tmp_path) == reason
    with pytest.raises(ReplayError) as refused:
        repeat.check_manifest(tmp_path)
    assert str(refused.value) == f"the replay is not complete: {reason}"


def test_every_cause_of_one_manifest_is_named():
    reason = replay_incomplete(_manifest(status="FAILED", dropped=1, evicted=2))
    assert reason == "the replay's status is FAILED; the replay dropped 1 event(s); the replay evicted 2 event(s)"


def test_a_manifest_without_the_new_fields_is_judged_by_status_and_dropped_events():
    old = {"status": "COMPLETED", "metrics": {"dropped_events": 0}}
    assert replay_incomplete(old) is None
    assert replay_incomplete({**old, "metrics": {"dropped_events": 2}}).startswith("the replay dropped 2 event(s); ")
    assert OLD in replay_incomplete({**old, "status": "TIMEOUT"})
    assert OLD not in replay_incomplete(_manifest(status="TIMEOUT"))


@pytest.mark.parametrize("manifest", [{}, {"status": "COMPLETED"}, {"status": "COMPLETED", "metrics": {}}, []])
def test_a_manifest_that_cannot_be_read_is_never_complete(manifest):
    assert replay_incomplete(manifest) == "no readable replay manifest"


def test_the_manifest_of_a_real_short_run_has_no_problem():
    run_id = f"replay_completeness_{os.getpid()}"
    run_dir = Path("data") / "runs" / run_id
    shutil.rmtree(run_dir, ignore_errors=True)
    kernel = build_kernel("frontier_living_world", 42, run_id)
    try:
        try:
            for _ in range(12):
                kernel.tick_once()
        finally:
            kernel.shutdown()
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert {"ticks_without_replay", "unwritten_chunks"} <= set(manifest) and "evicted_events" in manifest["metrics"]
        assert replay_incomplete(manifest) is None
        assert cog.replay_problem(run_dir) is None
        repeat.check_manifest(run_dir)
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
