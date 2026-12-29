"""TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES: each check fires once and stays quiet once.

The repeat tests use one ``ENTITY_MOVE`` entity update copied from the real replay chunk fixture, with its positions and targets changed.
"""
from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools.rpg_measure.replay_reader import ReplayError, iter_updates
from tools.test_architecture import nightly_batch_checks as checks
from tools.test_architecture import nightly_batch_compare as compare
from tools.test_architecture import nightly_batch_metrics as metrics
from tools.test_architecture import nightly_batch_repeat as repeat
from tools.test_architecture import nightly_batch_runs as runs
from tools.test_architecture import nightly_batch_state as state_walk

FIXTURE = Path(__file__).resolve().parents[2] / "tools" / "fixtures" / "replay_chunk_flw_s42"
FAR = [500.0, 0.0]


def _real_move() -> dict:
    for _tick, update in iter_updates(FIXTURE):
        for changes in update["entity_updates"].values():
            if (changes.get("task") or {}).get("work_kind_set") == "ENTITY_MOVE":
                return changes
    raise AssertionError("the fixture holds no ENTITY_MOVE")


def _changes(*, payload=None, mode=None, position=None, active=None):
    changes = copy.deepcopy(_real_move())
    changes["task"] = None if payload is None else {"work_kind_set": "ENTITY_MOVE", "payload_set": payload}
    changes["navigation"]["movement_mode_set"] = mode
    changes["new_position"] = position
    changes["active"] = active
    changes["combat"] = None
    return changes


def _replay(run_dir: Path, ticks, status="COMPLETED", dropped=0) -> Path:
    records = [{"event_type": "REFINED_UPDATE", "tick": tick, "payload": {"update": {"entity_updates": updates}}} for tick, updates in enumerate(ticks)]
    (run_dir / "chunk_0000.json").write_text(json.dumps(records))
    (run_dir / "manifest.json").write_text(json.dumps({"status": status, "metrics": {"dropped_events": dropped}}))
    return run_dir


def _bodies(*positions):
    return {eid: repeat._body(position, "WANDER", "ENTITY_ACT", {}) for eid, position in enumerate(positions, start=1)}


def _found(tmp_path, ticks, bodies):
    return repeat.walk(_replay(tmp_path, ticks), bodies, len(ticks))


def test_a_body_that_holds_one_move_without_getting_closer_is_flagged_once(tmp_path):
    payload = {"reason": "PANIC_RETREAT", "target_position": FAR}
    ticks = [{"1": _changes(payload=payload, mode="RETREAT")}] + [{}] * 249
    assert _found(tmp_path, ticks, _bodies((0.0, 0.0))) == [[1, 101, FAR, "PANIC_RETREAT"]]


def test_a_long_walk_that_keeps_getting_closer_stays_quiet(tmp_path):
    payload = {"reason": "KEEP_WALKING", "target_position": FAR}
    ticks = [{"1": _changes(payload=payload, position=[0.0, 0.0])}] + [{"1": _changes(position=[float(x), 0.0])} for x in range(1, 250)]
    assert _found(tmp_path, ticks, _bodies((0.0, 0.0))) == []


@pytest.mark.parametrize("mode, reason", [("GUARD", "CONTRACT_OBLIGATION_GUARD"), ("GUARD", "GUARDING_ALLY"), ("RETREAT", "KITING")])
def test_guards_and_kiting_stay_quiet(tmp_path, mode, reason):
    payload = {"reason": reason, "target_position": FAR, "target_id": 2}
    ticks = [{"1": _changes(payload=payload, mode=mode)}] + [{}] * 199
    assert _found(tmp_path, ticks, _bodies((0.0, 0.0), (9.0, 0.0))) == []


def test_a_pursuit_is_measured_to_the_target_body_and_a_flight_to_its_target_position(tmp_path):
    def ticks(mode, reason):
        payload = {"reason": reason, "target_position": FAR, "target_id": 2}
        return [{"1": _changes(payload=payload, mode=mode)}] + [{"2": _changes(position=[400.0 - x, 0.0])} for x in range(199)]

    assert _found(tmp_path, ticks("PURSUE", "CHASE"), _bodies((0.0, 0.0), (400.0, 0.0))) == []  # the quarry comes closer each tick
    assert _found(tmp_path, ticks("RETREAT", "PANIC_RETREAT"), _bodies((0.0, 0.0), (400.0, 0.0))) == [[1, 101, FAR, "PANIC_RETREAT"]]
    assert _found(tmp_path, ticks("PURSUE", "PANIC_RETREAT"), _bodies((0.0, 0.0), (400.0, 0.0))) == [[1, 101, FAR, "PANIC_RETREAT"]]


def test_a_held_move_ended_by_a_new_mode_and_a_dead_body_stay_quiet(tmp_path):
    payload = {"reason": "PANIC_RETREAT", "target_position": FAR}
    start = {"1": _changes(payload=payload, mode="RETREAT"), "2": _changes(payload=payload, mode="RETREAT")}
    ticks = [start, {"1": _changes(mode="HOLD"), "2": _changes(active=False)}] + [{}] * 198
    bodies = _bodies((0.0, 0.0), (0.0, 0.0))
    assert _found(tmp_path, ticks, bodies) == []
    assert (bodies[1].work_kind, bodies[1].payload) == ("ENTITY_ACT", {})


@pytest.mark.parametrize("kwargs, ticks", [({"status": "IN_PROGRESS"}, 1), ({"dropped": 3}, 1), ({}, 2)])
def test_an_incomplete_replay_is_refused(tmp_path, kwargs, ticks):
    with pytest.raises(ReplayError):
        repeat.walk(_replay(tmp_path, [{}], **kwargs), {}, ticks)


def test_an_unreadable_replay_reads_not_read_never_zero(tmp_path, monkeypatch):
    monkeypatch.setattr(repeat, "initial_bodies", lambda world, seed: {})
    run = SimpleNamespace(world="w", seed=42, run_dir=tmp_path, ticks=1)
    assert "manifest" in repeat.repeated_moves(run)["not_read"]
    _replay(tmp_path, [{}])
    assert repeat.repeated_moves(run) == {"count": 0, "examples": []}


# ---------------------------------------------------------------- the four hard rules


def test_the_private_names_the_batch_borrows_exist():
    from src.engine.candidate_selector import MovementCandidateSelector
    from src.observability.rpg_gate_metrics import (  # noqa: F401
        _check_food_source,
        _check_meat_books,
        _check_minted_coin,
        _check_unsourced_adds,
    )

    assert callable(MovementCandidateSelector.end_overwritten_move)


def _ledger_run(tmp_path, tally):
    from src.observability.run_ledger import LEDGER_LIVE_EVENT, LEDGER_TALLY_EVENT

    events = [{"event_type": LEDGER_LIVE_EVENT, "payload": {}}] + ([{"event_type": LEDGER_TALLY_EVENT, "payload": tally}] if tally else [])
    path = tmp_path / "simulation_events.jsonl"
    path.write_text("".join(json.dumps(e) + "\n" for e in events))
    return SimpleNamespace(events_path=path, state=SimpleNamespace(corpses={}))


def test_hard_rules_count_each_break_stay_quiet_on_clean_books_and_are_not_read_without_a_tally(tmp_path):
    from src.observability.run_ledger import UNSOURCED

    clean = {"hunger_drops": {}, "meat": {}, "coin_first": 10, "coin_last": 10, "declared_coin": 0, "adds": {}, "unsourced_examples": [], "world_events": {}}
    broken = {**clean, "hunger_drops": {"meat|without_transfer": 2}, "meat": {"made": 1.0}, "coin_last": 15, "adds": {f"meat|{UNSOURCED}": 1},
              "unsourced_examples": [{"id": 9}]}
    assert {rule: row["count"] for rule, row in metrics.hard_rules(_ledger_run(tmp_path, clean)).items()} == {"V1": 0, "V2": 0, "V6": 0, "V8": 0}
    assert {rule: row["count"] for rule, row in metrics.hard_rules(_ledger_run(tmp_path, broken)).items()} == {"V1": 2, "V2": 1, "V6": 1, "V8": 1}
    assert "closing tally" in metrics.hard_rules(_ledger_run(tmp_path, None))["not_read"]


# ---------------------------------------------------------------- the state walk


def test_a_planted_field_difference_is_named_and_set_order_is_not_a_difference():
    from src.core.state import AuthoritativeState

    base = AuthoritativeState(tick=1, seed=1, town_entity_ids={1, 9, 17}, transaction_trace=["a", "b"])
    digests = state_walk.field_digests(base)
    assert state_walk.field_digests(replace(base, town_entity_ids={17, 9, 1})) == digests
    planted = state_walk.field_digests(replace(base, terrain={(1, 2): "WALL"}))  # a field the canonical hash leaves out
    assert [name for name in digests if planted[name] != digests[name]] == ["terrain"]
    reordered = state_walk.field_digests(replace(base, transaction_trace=["b", "a"]))
    assert [name for name in digests if reordered[name] != digests[name]] == ["transaction_trace"]
    assert "movement_cache" not in digests and "feature_flags" in digests and not any(name.startswith("_") for name in digests)


# ---------------------------------------------------------------- the report


def _cell(world="w", seed=42, **extra):
    return {"world": world, "seed": seed, "people_deaths": 0, "person_ticks": 10, "species": {}, "deaths": [], "person_pairs": [], "final_hash": "h",
            "ticks_per_day": 100, "hard_rules": {rule: {"count": 0, "examples": []} for rule in checks.RULES}, "repeated_moves": {"count": 0, "examples": []},
            "quests": {"created": 0, "taken": 0, "finished": 0},
            "state_digests": {"terrain": "t"}, "hash_seed": "0", "wall_seconds": 30.0, "compute_seconds": 10.0, "ticks": 1000, **extra}


def _summary(*cells, **pair):
    return {"sha": "s", "cells": list(cells), "hash_pair": {**cells[0], "hash_seed": "1", **pair}}


def _broken(rule, **extra):
    cell = _cell(**extra)
    cell["hard_rules"][rule] = {"count": 3, "examples": [{"x": 1}]}
    return cell


def test_a_clean_batch_is_green_and_lists_tick_time():
    result = compare.report([_summary(_cell())], {})
    assert not result["red"] and "| w | 42 | 0 | 0 | 0 | 0 | 0 | 20.0 | not recorded |" in result["markdown"]


def test_a_repeated_move_is_listed_and_raises_nothing():
    cell = _cell(repeated_moves={"count": 1, "examples": [[5, 300, 7, "CHASE"]]})
    result = compare.report([_summary(cell)], {})
    assert not result["red"] and "body 5, tick 300, target 7, reason CHASE" in result["markdown"]


def test_a_hash_difference_alarms_and_a_missing_or_same_seed_pair_is_not_read():
    result = compare.report([_summary(_cell(), state_digests={"terrain": "u"})], {})
    assert result["alarm"] and result["alarms"] == ["hash seeds: w seed 42 differs between hash seeds 0 and 1 in: terrain"]
    for summary in (_summary(_cell(), hash_seed="0"), _summary(_cell(), error="no document"), {"sha": "s", "cells": [_cell()]}):
        result = compare.report([summary], {})
        assert result["red"] and not result["alarm"] and "hash seeds" in result["not_read"][0]


def test_a_hand_run_without_the_pair_seed_is_not_compared_and_a_batch_is_not_read():
    summary = {**_summary(_cell(seed=43)), "seeds": [43], "batch": False, "hash_pair": {"world": "w", "seed": 42, "error": "no document"}}
    result = compare.report([summary], {})
    assert not result["red"] and "hash seeds: not compared, seed 42 is not in this run" in result["markdown"]
    result = compare.report([{**summary, "batch": True}], {})
    assert result["red"] and "hash seeds" in result["not_read"][0]


@pytest.mark.parametrize("fault", [AttributeError, IndexError, RuntimeError])
def test_a_fault_inside_an_added_check_reads_not_read_and_does_not_fail_the_cell(monkeypatch, tmp_path, fault):
    def broken(*_args, **_kwargs):
        raise fault("boom")

    monkeypatch.setattr(repeat, "initial_bodies", broken)
    monkeypatch.setattr(state_walk, "field_digests", broken)
    run = SimpleNamespace(world="w", seed=42, run_dir=tmp_path, ticks=1)
    assert repeat.repeated_moves(run) == {"not_read": f"{fault.__name__}: boom"}
    assert metrics.state_digests(object()) == {"not_read": f"{fault.__name__}: boom"}


def test_an_object_with_only_private_attributes_is_not_read_as_equal():
    class Hidden:
        def __init__(self):
            self._value = 1

    with pytest.raises(TypeError, match="Hidden"):
        state_walk.plain(Hidden())


@pytest.mark.parametrize("rule", list(checks.RULES))
def test_a_broken_hard_rule_alarms_unless_that_rule_of_that_world_is_known(rule):
    new = [_summary(_broken(rule))]
    assert compare.report(new, {})["alarm"]
    known = compare.report(new, {"last good batch": [_summary(_broken(rule))]}, known_breaks={"w": {rule: "TCK-A"}})
    assert not known["red"] and f"broken x3, TCK-A; last batch: 3" in known["markdown"]
    assert compare.report(new, {}, known_breaks={"other": {rule: "TCK-A"}})["alarm"]


def test_an_entry_that_stops_breaking_is_named():
    result = compare.report([_summary(_cell())], {}, known_breaks={"w": {"V6": "TCK-A"}})
    assert not result["red"] and "w: V6 no longer breaks; remove TCK-A" in result["markdown"]


@pytest.mark.parametrize("key, value", [("hard_rules", {"not_read": "no tally"}), ("repeated_moves", {"not_read": "no manifest"}), ("compute_seconds", None)])
def test_a_check_without_data_is_red_and_reads_not_read(key, value):
    cell = _cell(**{key: value})
    if value is None:
        del cell[key]
    result = compare.report([_summary(cell)], {})
    assert result["red"] and not result["alarm"] and result["not_read"] and "not read" in result["markdown"]


def test_known_rule_breaks_refuses_an_unknown_rule(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("known_rule_breaks: {w: {V3: TCK-A}}\n")
    with pytest.raises(ValueError, match="known_rule_breaks"):
        runs.load_settings(path)


def test_the_pair_cell_runs_under_the_other_hash_seed_and_is_collected(tmp_path, monkeypatch):
    seen = {}

    def run(command, cwd, env, timeout):
        seen.update(env=env, command=command)
        Path(command[command.index("--out") + 1]).write_text(json.dumps({"sha": "abc", "status": "ok", "metrics": [{"hash_seed": "1"}]}))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(runs.subprocess, "run", run)
    args = runs.build_parser().parse_args(["hash-cell", "--sha", "abc", "--out", str(tmp_path), "--config", str(Path(__file__).parents[3] / runs.CONFIG)])
    assert args.handler(args) == 0
    assert seen["env"]["PYTHONHASHSEED"] == "1" and "crowded_frontier" in seen["command"]
    cell = runs.cell_of(tmp_path, "crowded_frontier", 42, "abc")
    assert cell["hash_seed"] == "1" and "error" not in cell and "wall_seconds" in cell
