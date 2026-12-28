"""TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED: the three quest counts, on built replays in the form the engine writes."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools.test_architecture import nightly_batch_compare as compare
from tools.test_architecture import nightly_batch_quests as quests


def _quest(pid="q1", status="ACTIVE"):
    return {"id": pid, "kind": "QUEST", "status": "ACTIVE", "quest_status": status}


def _change(*projects, current=None, quest=None, alive=None):
    strategic = {"projects_add_or_update": list(projects), "current_project_id_set": current}
    return {"strategic": strategic, "quest": quest, "combat": None if alive is None else {"alive_set": alive}}


def _status(pid, status, parts=()):
    return {"quest_id": pid, "progress_delta": 0.0, "status_set": status, "multi_updates": list(parts)}


def _replay(run_dir: Path, ticks, **manifest) -> Path:
    records = [{"event_type": "REFINED_UPDATE", "tick": tick, "payload": {"update": {"entity_updates": updates}}} for tick, updates in enumerate(ticks)]
    (run_dir / "chunk_0000.json").write_text(json.dumps(records))
    (run_dir / "manifest.json").write_text(json.dumps({"status": "COMPLETED", "metrics": {"dropped_events": 0}, **manifest}))
    return run_dir


def _count(run_dir, ticks, length=None):
    return quests.quests(SimpleNamespace(run_dir=_replay(run_dir, ticks), ticks=len(ticks) if length is None else length))


def _counts(created, taken, finished):
    return {"created": created, "taken": taken, "finished": finished}


def test_a_quest_created_and_never_taken(tmp_path):
    assert _count(tmp_path, [{"1": _change(_quest())}]) == _counts(1, 0, 0)


def test_a_quest_taken_and_then_dropped_stays_taken(tmp_path):
    ticks = [{"1": _change(_quest())}, {"1": _change(current="q1")}, {"1": _change(current="")}]
    assert _count(tmp_path, ticks) == _counts(1, 1, 0)


def test_a_finished_quest_sent_again_and_then_paid_counts_once_and_progress_alone_does_not_finish(tmp_path):
    ticks = [{"1": _change(_quest(), current="q1"), "2": _change(_quest("q2"), quest=_status("q2", None))},
             {"1": _change(quest=_status("q1", "REWARD_PENDING"))},
             {"1": _change(quest=_status("q1", "REWARD_PENDING"))},
             {"1": _change(_quest(status="REWARDED"), quest=_status("q1", "REWARDED"))}]
    assert _count(tmp_path, ticks) == _counts(2, 1, 1)


@pytest.mark.parametrize("status", quests.FINISHED)
def test_a_project_record_with_a_finished_status_finishes_the_quest(tmp_path, status):
    assert _count(tmp_path, [{"1": _change(_quest(status=status))}]) == _counts(1, 0, 1)


def test_a_quest_taken_by_a_body_that_dies_is_still_counted(tmp_path):
    ticks = [{"1": _change(_quest(), current="q1")}, {"1": _change(alive=False)}, {}]
    assert _count(tmp_path, ticks) == _counts(1, 1, 0)


def test_a_quest_finished_and_removed_before_the_end_is_still_counted(tmp_path):
    removed = _change(current="")
    removed["strategic"]["projects_remove"] = ["q1"]
    ticks = [{"1": _change(_quest(), current="q1")}, {"1": _change(quest=_status("q1", "COMPLETED"))}, {"1": removed}]
    assert _count(tmp_path, ticks) == _counts(1, 1, 1)


def test_one_project_id_on_two_bodies_counts_twice_and_another_project_never_counts(tmp_path):
    route = {"id": "route", "kind": "QUEST", "status": "COMPLETED"}  # a route to go and accept a quest: kind QUEST, no quest status
    hunt = {"id": "hunt", "kind": "COMBAT", "status": "ACTIVE"}
    ticks = [{"1": _change(_quest(), hunt, current="hunt"), "2": _change(_quest(), route, current="route")}]
    assert _count(tmp_path, ticks) == _counts(2, 0, 0)


def test_two_quests_of_one_body_in_one_tick_both_finish(tmp_path):
    both = _status("MULTI", None, [_status("q1", "REWARD_PENDING"), _status("q2", "REWARDED")])
    ticks = [{"1": _change(_quest("q1"), _quest("q2"))}, {"1": _change(quest=both)}]
    assert _count(tmp_path, ticks) == _counts(2, 0, 2)


def test_a_world_without_quests_reads_zero(tmp_path):
    assert _count(tmp_path, [{"1": _change()}, {}]) == _counts(0, 0, 0)


@pytest.mark.parametrize("ticks, length, manifest, reason", [
    ([{}], 2, {}, "1 tick"),
    ([{}], 1, {"status": "IN_PROGRESS"}, "not complete"),
    ([{"1": _change({"id": "q1", "quest_status": "ACTIVE"}, quest=_status("q1", 2))}], 1, {}, "unknown quest status"),
    ([{"1": {"strategic": {"projects_add_or_update": [{"quest_status": "ACTIVE"}]}}}], 1, {}, "KeyError"),
])
def test_an_incomplete_or_broken_replay_is_not_read(tmp_path, ticks, length, manifest, reason):
    _replay(tmp_path, ticks, **manifest)
    found = quests.quests(SimpleNamespace(run_dir=tmp_path, ticks=length))
    assert set(found) == {"not_read"} and reason in found["not_read"]


def test_a_missing_manifest_or_an_unreadable_chunk_is_not_read(tmp_path):
    run = SimpleNamespace(run_dir=tmp_path, ticks=1)
    assert "manifest" in quests.quests(run)["not_read"]
    _replay(tmp_path, [{}])
    (tmp_path / "chunk_0000.json").write_text("[{")
    assert "chunk_0000.json" in quests.quests(run)["not_read"]


def _report(block):
    cell = {"world": "w", "seed": 42, "people_deaths": 0, "person_ticks": 10, "species": {}, "deaths": [], "person_pairs": [], "final_hash": "h",
            "ticks_per_day": 100, "hard_rules": {rule: {"count": 0, "examples": []} for rule in ("V1", "V2", "V6", "V8")},
            "repeated_moves": {"count": 0, "examples": []}, "state_digests": {"terrain": "t"}, "hash_seed": "0", "wall_seconds": 30.0,
            "compute_seconds": 10.0, "ticks": 1000}
    if block is not None:
        cell["quests"] = block
    return {"sha": "s", "cells": [cell], "hash_pair": {**cell, "hash_seed": "1"}}


def test_the_report_shows_zero_and_not_read_differently_and_names_the_reason():
    zero = compare.report([_report(_counts(0, 0, 0))], {})
    assert not zero["red"] and "| quests created | quests taken | quests finished |" in zero["markdown"]
    assert "| 20.0 | not recorded | 0 | 0 | 0 |" in zero["markdown"]
    unread = compare.report([_report({"not_read": "no manifest"})], {})
    assert unread["red"] and not unread["alarm"]
    assert "| 20.0 | not recorded | not read | not read | not read |" in unread["markdown"]
    assert "w seed 42: quests not read (no manifest)" in unread["not_read"]


def test_a_reference_batch_without_the_block_does_not_break_the_report():
    result = compare.report([_report(_counts(3, 2, 1))], {"last good batch": [_report(None)]})
    assert not result["red"] and "| 3 | 2 | 1 |" in result["markdown"]
