"""TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES: the three counts, their "not measured" cases and one real run."""
from __future__ import annotations

import json
import shutil
from dataclasses import replace
from types import SimpleNamespace

from tools.rpg_measure import cause_record_reader as reader
from tools.test_architecture import nightly_batch_logic as logic
from tools.test_architecture import nightly_batch_metrics as metrics

ZERO = {"blows": 0, "meals": 0, "loot": 0, "moves": 0}


def _record(*rows):
    return reader.Record({}, list(rows), {"tick": 10})


def _died(eid, row_tick):
    return {"type": "death", "tick": row_tick, "eid": eid, "cause": "COMBAT"}


def _replay(run_dir, updates, **manifest):
    run_dir.mkdir(exist_ok=True)
    doc = {"status": "COMPLETED", "metrics": {"dropped_events": 0}, "ticks_without_replay": {"total": 0, "ranges": []}, **manifest}
    (run_dir / "manifest.json").write_text(json.dumps(doc))
    rows = [{"event_type": "REFINED_UPDATE", "tick": tick, "payload": {"update": {"entity_updates": entities}}} for tick, entities in enumerate(updates)]
    (run_dir / "chunk_0001.json").write_text(json.dumps(rows))
    return run_dir


def _state(**alive):
    return SimpleNamespace(entities={int(eid[1:]): _body(value, value) for eid, value in alive.items()})


def _body(alive, active):
    return SimpleNamespace(combat=SimpleNamespace(alive=alive), lifecycle=SimpleNamespace(active=active))


def test_only_what_comes_after_the_death_tick_is_counted(tmp_path):
    blow = lambda tick: {"attacker_id": 1, "defender_id": 2, "tick": tick, "damage": 3}  # noqa: E731
    step = {"new_position": [1, 1]}
    # body 1 died in tick 1 (its cause row says 2): what it did in ticks 0 and 1 is its own, ticks 2 and 3 are not
    run_dir = _replay(tmp_path / "run", [{"1": step}, {"1": {**step, "fight_blows": [blow(1)]}}, {"1": {**step, "fight_blows": [blow(2)]}, "2": {"fight_blows": [blow(2)]}}, {"1": step}])
    record = _record(_died(1, 2), {"type": "meal", "tick": 2, "eid": 1}, {"type": "meal", "tick": 3, "eid": 1}, {"type": "loot", "tick": 4, "eid": 1},
                     {"type": "loot", "tick": 4, "eid": 2})
    assert logic.dead_acts(record, run_dir, 4, _state(b1=False, b2=True)) == {"blows": 1, "meals": 1, "loot": 1, "moves": 2}
    assert logic.dead_acts(_record(), run_dir, 4, _state()) == ZERO


def test_missing_or_partial_data_is_not_read_and_never_zero(tmp_path):
    record = _record(_died(1, 1))
    assert "not_read" in logic.dead_acts(record, tmp_path / "none", 1, _state())
    short = _replay(tmp_path / "short", [{}])
    assert "1 of 2 ticks" in logic.dead_acts(record, short, 2, _state())["not_read"]
    dropped = _replay(tmp_path / "dropped", [{}], metrics={"dropped_events": 4})
    assert "dropped 4" in logic.dead_acts(record, dropped, 1, _state())["not_read"]
    assert "alive at the end" in logic.dead_acts(record, short, 1, _state(b1=True))["not_read"]
    assert "not_read" in metrics.inheritances(SimpleNamespace(events_path=tmp_path / "none.jsonl", run_dir=tmp_path))


def test_a_deactivated_body_is_measured_although_its_combat_alive_is_still_set(tmp_path):
    run_dir = _replay(tmp_path / "run", [{}])
    old_age = SimpleNamespace(entities={1: _body(True, False)})
    assert logic.dead_acts(_record(_died(1, 1)), run_dir, 1, old_age) == ZERO
    assert "alive at the end" in logic.dead_acts(_record(_died(1, 1)), run_dir, 1, SimpleNamespace(entities={1: _body(True, True)}))["not_read"]


def test_the_inherit_rows_of_the_tally_are_summed_by_result():
    transfers = {"a|INHERIT|accepted": 3, "b|INHERIT|accepted": 2, "a|INHERIT|rejected": 1, "a|CORPSE|accepted": 9}
    assert logic.inheritances(transfers) == {"accepted": 5, "rejected": 1}
    assert logic.inheritances({}) == {"accepted": 0, "rejected": 0}


def test_the_report_sums_the_seeds_and_says_not_measured_for_a_cell_without_the_count():
    cell = {"world": "w", "seed": 42, "events": {"level_up": 2}, "inheritances": {"accepted": 1, "rejected": 0}, "dead_acts": ZERO}
    other = {**cell, "seed": 43, "events": {}}
    assert logic.world_counts([cell, other]) == ["2", "2/0", "0/0/0/0"]
    for broken in ({"world": "w", "seed": 43, "error": "no document"}, {**other, "inheritances": {"not_read": "x"}, "dead_acts": {"not_read": "y"}, "events": None}):
        broken = {k: v for k, v in broken.items() if v is not None}
        assert logic.world_counts([cell, broken]) == ["not measured"] * 3
    lines = logic.report_lines([cell], [{"world": "w", "seed": 42}])
    assert "| w | 2 (not measured) | 1/0 (not measured) | 0/0/0/0 (not measured) |" in lines
    assert any("tick of death: not measured" in line for line in lines)
    assert "| w | 2 | 1/0 | 0/0/0/0 |" in logic.report_lines([cell], None)


def test_a_real_run_in_which_the_logic_runs_counts_it(tmp_path, monkeypatch):
    from src.core.updates import EntityUpdate, RewardUpdate
    from src.engine.evolution import EvolutionSystem
    from src.worldbuilding.compiler import WorldCompiler
    from tools.test_architecture.rpg_gate_run import RunArtifacts, build_kernel, event_stats


    monkeypatch.setenv("OBS_CAUSE_RECORD_DIR", str(tmp_path))
    compile_world, evolve = WorldCompiler.compile, EvolutionSystem.evaluate
    chosen = {}

    def compile_with_a_dying_body(*args, **kwargs):
        """The world as compiled, with one body at the end of its life, some coin and a named heir: it dies of old age whatever it chooses."""
        state, report = compile_world(*args, **kwargs)
        chosen["dying"], chosen["heir"] = sorted(state.entities)[:2]
        body = state.entities[chosen["dying"]]
        body = replace(body, inventory=replace(body.inventory, gold=5),
                       lifecycle=replace(body.lifecycle, age_ticks=body.lifecycle.max_age_ticks, heir_entity_id=chosen["heir"]))
        return replace(state, entities={**state.entities, chosen["dying"]: body}), report

    def evolve_with_one_reward(state, update):
        """The heir is given enough points to level up, once; the real evolution phase does the rest."""
        heir = chosen["heir"]
        if not chosen.get("rewarded"):
            chosen["rewarded"] = True
            reward = replace(update.entity_updates.get(heir) or EntityUpdate(entity_id=heir), reward=RewardUpdate(xp_gain=100_000))
            update = update.replace(entity_updates={**update.entity_updates, heir: reward})
        return evolve(state, update)

    monkeypatch.setattr(WorldCompiler, "compile", staticmethod(compile_with_a_dying_body))
    monkeypatch.setattr(EvolutionSystem, "evaluate", staticmethod(evolve_with_one_reward))
    run_id = f"test-nightly-logic-{tmp_path.name}"
    run_dir = metrics.Path("data") / "runs" / run_id
    try:
        kernel = build_kernel("crowded_frontier", 42, run_id)
        try:
            for _ in range(150):
                kernel.tick_once()
        finally:
            kernel.shutdown()
        record = reader.load(str(metrics._record_path(run_dir)))
        artifacts = RunArtifacts("crowded_frontier", 42, 150, "sha", kernel.state, run_dir, (42,), event_stats(kernel))
        (cell,) = metrics.compute(artifacts)
        # control for the dead-body count: the same records with a mover declared dead at the start must count its later moves
        mover = next(int(sid) for tick, update in logic.replay_reader.iter_updates(run_dir) if tick > 0
                     for sid, change in update["entity_updates"].items() if change.get("new_position") and int(sid) != chosen["dying"])
        planted = reader.Record(record.header, record.rows + [_died(mover, 1)], record.footer)
        moved = logic.dead_acts(planted, run_dir, 150, SimpleNamespace(entities={}))
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)  # exactly this test's run, by id
    life = kernel.state.entities[chosen["dying"]].lifecycle
    assert not life.active and life.death_reason == "OLD_AGE", "the planted body did not die"
    assert any(row["eid"] == chosen["dying"] for row in record.of("death"))
    assert cell["events"]["level_up"] > 0
    assert cell["inheritances"]["accepted"] >= 1
    assert cell["dead_acts"] == ZERO
    assert moved["moves"] > 0
