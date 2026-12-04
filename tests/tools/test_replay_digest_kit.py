"""The replay-digest AC2 kit (TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK): the compare script's mask, controls, step-0 pair check and verdicts, on small synthetic chunks.
No simulation runs here."""
from __future__ import annotations

import copy
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tools.rpg_measure import replay_digest_compare as cmp

KIT = Path(cmp.__file__).parent
KEYS = KIT / "replay_digest_wall_clock_keys.jsonl"


def _events(n: int = 3, timer: float = 1.0, world_time: int = 0):
    out = []
    for t in range(n):
        out.append({"tick": t, "system": "KERNEL", "event_type": "REFINED_UPDATE", "causal_id": None, "payload": {
            "tick": t, "world_time": world_time + t, "fingerprint": "f",
            "update": {"metric_counters": {"cooperation_phase_ms": timer + t, "phase_runs": 4}, "sub_phase_costs": {"economy": timer * 2, "locomotion": timer * 3}, "entity_updates": {"1": {"readiness_delta": 0.5}}}}})
        out.append({"tick": t, "system": "KERNEL", "event_type": "TICK_END", "causal_id": None, "payload": {"hash": "h", "scheme": "flat-sha256-v5", "digest_status": "computed"}})
    return out


def _write(path: Path, events) -> Path:
    path.write_text(json.dumps(events))
    return path


def test_the_launcher_pins_the_sha256_of_the_key_file_it_ships():
    launcher = (KIT / "replay_digest_launch.sh").read_text()
    pinned = re.search(r"KEYS_SHA256=\$\{REPLAY_DIGEST_KEYS_SHA256:-([0-9a-f]{64})\}", launcher).group(1)
    assert pinned == hashlib.sha256(KEYS.read_bytes()).hexdigest()


def test_the_launcher_is_valid_shell_and_names_step_zero_and_both_arms():
    launcher = KIT / "replay_digest_launch.sh"
    assert subprocess.run(["bash", "-n", str(launcher)]).returncode == 0
    text = launcher.read_text()
    assert "STEP 0" in text and "key list incomplete" in text and "pinned_elsewhere" in text
    assert re.search(r"NEW_SHA=\$\{REPLAY_DIGEST_NEW:-[0-9a-f]{40}\}", text) and re.search(r"BASE_SHA=\$\{REPLAY_DIGEST_BASE:-[0-9a-f]{40}\}", text)


def test_the_mask_keeps_the_keys_and_masks_exactly_the_frozen_leaves():
    mask = cmp.load_mask(KEYS)
    ev = _events(1)[0]
    assert cmp.mask_event(ev, mask) == 1 + 2
    upd = ev["payload"]["update"]
    assert upd["metric_counters"] == {"cooperation_phase_ms": None, "phase_runs": 4}
    assert upd["sub_phase_costs"] == {"economy": None, "locomotion": None}
    assert upd["entity_updates"] == {"1": {"readiness_delta": 0.5}}


def test_the_positive_control_holds_on_a_chunk_and_fails_on_a_chunk_with_no_timers(tmp_path):
    chunk = _write(tmp_path / "c.json", _events())
    assert cmp.run_control(chunk, KEYS)["ok"] is True
    bare = _write(tmp_path / "bare.json", [{"tick": 0, "event_type": "TICK_END", "payload": {"hash": "h"}}])
    assert cmp.run_control(bare, KEYS)["ok"] is False  # no timer leaf to change, no world_time: the control must not pass vacuously


def test_pair_is_ok_when_only_timers_differ_and_names_the_leaf_when_something_else_differs(tmp_path):
    a = _write(tmp_path / "a.json", _events(timer=1.0))
    b = _write(tmp_path / "b.json", _events(timer=7.0))
    assert cmp.run_pair(a, b, KEYS)["ok"] is True
    other = _events(timer=7.0)
    other[0]["payload"]["update"]["entity_updates"]["1"]["readiness_delta"] = 0.75
    c = _write(tmp_path / "c.json", other)
    res = cmp.run_pair(a, c, KEYS)
    assert res["ok"] is False and res["equal_masked"] is False
    assert any("readiness_delta" in p for p in res["differing_leaves_masked"]), res["differing_leaves_masked"]
    assert "INCOMPLETE" in res["reading"]


def test_pair_of_two_identical_chunks_is_a_meaningless_control(tmp_path):
    a = _write(tmp_path / "a.json", _events())
    res = cmp.run_pair(a, a, KEYS)
    assert res["equal_masked"] and res["equal_unmasked"] and res["ok"] is False and "meaningless" in res["reading"]


def _cell(out: Path, arm: str, world: str, events, final_hash: str = "H", rc: str = "0"):
    (out / "cells").mkdir(parents=True, exist_ok=True)
    (out / "cells" / f"{arm}_{world}.rc").write_text(rc)
    (out / "cells" / f"{arm}_{world}.json").write_text(json.dumps({"final_hash": final_hash, "final_tick": 2000}))
    d = out / "rundirs" / f"{arm}_{world}"
    d.mkdir(parents=True, exist_ok=True)
    for i in range(2):
        _write(d / f"chunk_{i:04d}.json", copy.deepcopy(events))


def _compare(out: Path, *extra):
    return cmp.main(["compare", str(out), str(KEYS), "w", *extra])


def test_compare_passes_when_only_timers_differ_and_records_raw_sha_as_information(tmp_path):
    _cell(tmp_path, "new", "w", _events(timer=1.0))
    _cell(tmp_path, "base", "w", _events(timer=9.0))
    assert _compare(tmp_path) == 0
    doc = json.loads((tmp_path / "compare.json").read_text())
    assert doc["verdict"] == "PASS" and doc["worlds"][0]["raw_chunk_sha256_equal_count"] == 0


def test_compare_fails_on_a_non_timer_difference_or_a_different_final_hash(tmp_path):
    changed = _events(timer=1.0)
    changed[0]["payload"]["world_time"] += 1
    _cell(tmp_path, "new", "w", changed)
    _cell(tmp_path, "base", "w", _events(timer=1.0))
    assert _compare(tmp_path) == 1 and json.loads((tmp_path / "compare.json").read_text())["verdict"] == "FAIL"
    other = tmp_path / "o2"
    _cell(other, "new", "w", _events(), final_hash="A")
    _cell(other, "base", "w", _events(), final_hash="B")
    assert _compare(other) == 1 and json.loads((other / "compare.json").read_text())["verdict"] == "FAIL"


@pytest.mark.parametrize("break_it", ["rc", "chunk_count", "no_chunks", "no_final_hash"])
def test_compare_is_void_on_a_bad_exit_a_chunk_count_difference_missing_chunks_or_a_missing_final_hash(tmp_path, break_it):
    _cell(tmp_path, "new", "w", _events())
    _cell(tmp_path, "base", "w", _events())
    if break_it == "rc":
        (tmp_path / "cells" / "base_w.rc").write_text("1")
    elif break_it == "chunk_count":
        (tmp_path / "rundirs" / "base_w" / "chunk_0001.json").unlink()
    elif break_it == "no_chunks":
        for c in (tmp_path / "rundirs" / "new_w").glob("chunk_*.json"):
            c.unlink()
    else:
        (tmp_path / "cells" / "new_w.json").write_text(json.dumps({"final_tick": 2000}))
    assert _compare(tmp_path) == 1
    assert json.loads((tmp_path / "compare.json").read_text())["verdict"] == "VOID"


# --- RUN_START and the per-tick trail (TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE) ----------------------------------

def _run_start(digest: str = "S"):
    return {"tick": 0, "system": "KERNEL", "event_type": "RUN_START", "causal_id": None, "payload": {"hash": digest, "scheme": "flat-sha256-v5", "digest_status": "computed"}}


def _arm(out: Path, arm: str, chunks, has_switch: bool):
    """One arm's cell with these chunks (a list of event lists) and the arm document's record of the tree's switch field."""
    _cell(out, arm, "w", [])
    (out / "cells" / f"{arm}_w.json").write_text(json.dumps({"final_hash": "H", "final_tick": 2000, "has_replay_digest_every_tick": has_switch}))
    for i, events in enumerate(chunks):
        _write(out / "rundirs" / f"{arm}_w" / f"chunk_{i:04d}.json", copy.deepcopy(events))


def _verdict(out: Path):
    code = _compare(out)
    doc = json.loads((out / "compare.json").read_text())
    return code, doc["verdict"], " | ".join(doc["void_reasons"])


@pytest.mark.parametrize("new_switch,base_switch", [(True, False), (True, True), (False, False)])
def test_run_start_is_left_out_of_the_chunk_compare_when_each_arm_has_the_count_its_tree_writes(tmp_path, new_switch, base_switch):
    first, second = _events(2), _events(2, world_time=5)
    for arm, has in (("new", new_switch), ("base", base_switch)):
        _arm(tmp_path, arm, [([_run_start()] if has else []) + first, second], has)
    assert _verdict(tmp_path) == (0, "PASS", "")


@pytest.mark.parametrize("has_switch,starts", [(True, 0), (True, 2), (False, 1)])
def test_a_run_start_count_the_arms_tree_does_not_write_voids_the_cell(tmp_path, has_switch, starts):
    _arm(tmp_path, "new", [[_run_start()] * starts + _events(2), _events(2)], has_switch)
    _arm(tmp_path, "base", [_events(2), _events(2)], False)
    code, verdict, reasons = _verdict(tmp_path)
    assert (code, verdict) == (1, "VOID") and f"new_w: {starts} RUN_START events, expected {int(has_switch)}" in reasons


@pytest.mark.parametrize("arms", [("new",), ("base",), ("new", "base")])
def test_a_null_tick_end_hash_voids_the_cell_even_when_both_arms_agree(tmp_path, arms):
    for arm in ("new", "base"):
        events = _events(2)
        if arm in arms:
            events[1]["payload"] = {"hash": None, "scheme": "flat-sha256-v5", "digest_status": "not_computed_cadence"}
        _arm(tmp_path, arm, [events, _events(2)], False)
    code, verdict, reasons = _verdict(tmp_path)
    assert (code, verdict) == (1, "VOID") and "TICK_END events with a null hash" in reasons


def test_a_chunk_boundary_moved_by_run_start_voids_the_cell_with_that_reason(tmp_path):
    first, second = _events(2), _events(2, world_time=5)
    _arm(tmp_path, "new", [[_run_start()] + first[:-1], first[-1:] + second], True)  # the extra event pushed one event into the next chunk
    _arm(tmp_path, "base", [first, second], False)
    code, verdict, reasons = _verdict(tmp_path)
    assert (code, verdict) == (1, "VOID") and "chunk boundaries differ although the events without RUN_START are equal" in reasons


def test_different_run_start_payloads_in_two_arms_that_both_write_one_fail_the_compare(tmp_path):
    _arm(tmp_path, "new", [[_run_start("A")] + _events(2), _events(2)], True)
    _arm(tmp_path, "base", [[_run_start("B")] + _events(2), _events(2)], True)
    assert _verdict(tmp_path)[:2] == (1, "FAIL")


def test_the_arm_turns_the_switch_on_records_the_field_and_writes_a_full_trail(tmp_path):
    """The real arm on two ticks of a real world: this tree has the field, so every TICK_END is hashed and the arm document says so."""
    world, seed = "frontier_living_world", 987
    run_dir = Path("data") / "runs" / f"rd_{world}_{seed}"
    shutil.rmtree(run_dir, ignore_errors=True)
    out = tmp_path / "arm.json"
    try:
        done = subprocess.run([sys.executable, "-B", str(KIT / "replay_digest_arm.py"), world, str(seed), "2", str(out)], capture_output=True, text=True, timeout=55)
        assert done.returncode == 0, done.stderr[-2000:]
        assert json.loads(out.read_text())["has_replay_digest_every_tick"] is True
        events = [e for c in sorted(run_dir.glob("chunk_*.json")) for e in json.loads(c.read_text())]
        assert [e["payload"]["hash"] is not None for e in events if e["event_type"] == "TICK_END"] == [True, True]
        assert cmp.trail_voids("arm", events, json.loads(out.read_text())) == []
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)

