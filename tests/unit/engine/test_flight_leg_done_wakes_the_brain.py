"""TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS: the wake, the end of the leg, and both dispatchers."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.concurrency_law import WorkClass
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, TaskComponent
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.core.work import WorkItem
from src.core.worker_protocol import WorkerPacket
from src.engine import candidate_selector
from src.engine.candidate_selector import MovementCandidateSelector as MCS
from src.engine.executor import ConcurrentExecutionAdapter, LocalSequentialExecutor
from src.engine.scheduler import DeterministicScheduler
from src.engine.tactical import TacticalDecisionSystem
from src.engine.worker_logic import default_simulation_worker
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME

TICK = 7
AT, FAR = (10.0, 10.0), (20.0, 10.0)
IDLE = ("ENTITY_ACT", {}, True, None)


def _body(reason="PANIC_RETREAT", target=AT, moved=TICK - 1, home=None):
    body = (V2EntityBuilder(1).kind("human").location(*AT).combat(hp=20, max_hp=100, alive=True, readiness=0.0).lifecycle(active=True)
            .biological(hunger=0.0, sleep_debt=0.0).build())
    navigation = replace(body.navigation, target=target, movement_mode=MovementMode.RETREAT, last_moved_tick=moved, home_position=home,
                         leash_radius=5.0 if home is not None else 0.0)
    payload = {"target_position": target}
    if reason:
        payload["reason"] = reason
    return replace(body, navigation=navigation, task=TaskComponent(work_kind="ENTITY_MOVE", payload=payload))


def _state(body):
    return AuthoritativeState(tick=TICK, seed=42, world_time=DAY_WORLD_TIME, entities={body.id: body}, town_center=AT)


def _work_kinds(body):
    return [item.work_kind for item in DeterministicScheduler().select_work(_state(body))[0] if item.owner_id == body.id]


BESIDE = (11.0, 10.0)  # one tile from the body: the leg has arrived, and its target is not the body's own tile


@pytest.mark.parametrize("body", [_body(), _body("LEASH_RETURN", home=AT), _body("FLEE_THREAT", target=BESIDE, moved=None),
                                  _body("FLEE_THREAT", target=BESIDE, moved=TICK - 2), _body("KEEP_DISTANCE")],
                         ids=["panic_retreat", "leash_return", "ended_without_a_step", "ended_after_an_earlier_step", "keeping_away"])
def test_a_finished_flight_leg_is_brain_work_on_the_next_tick_at_no_readiness(body):
    assert _work_kinds(body) == ["ENTITY_BRAIN"]


@pytest.mark.parametrize("body", [
    _body(moved=None),          # cornered: its point is its own tile and it has not stepped
    _body(moved=TICK - 2),      # the step is not the one of the tick just resolved
    _body(target=FAR),          # still walking
    _body(reason="REGROUP"),    # arrived, not a flight
    _body(reason=None),
], ids=["cornered", "stepped_earlier", "still_walking", "regroup", "no_reason"])
def test_no_other_held_move_is_woken(body):
    assert not MCS.flight_leg_done(body, TICK)
    assert _work_kinds(body) == []


def test_a_body_that_is_dead_is_not_woken_by_its_finished_leg():
    body = _body()
    dead = replace(body, combat=replace(body.combat, hp=0, alive=False))

    assert MCS.flight_leg_done(body, TICK) and not MCS.flight_leg_done(dead, TICK)


def _shape(update):
    return (update.task.work_kind_set, dict(update.task.payload_set), bool(update.navigation.target_clear), update.navigation.target_set)


def test_a_decision_that_issues_no_task_ends_the_leg_and_one_that_does_is_left_alone():
    nothing = EntityUpdate(entity_id=1)
    assert _shape(MCS.end_finished_move(_body(), _state(_body()), nothing)) == IDLE

    decided = EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": FAR}))
    assert MCS.end_finished_move(_body(), _state(_body()), decided) is decided
    assert MCS.end_finished_move(_body(target=FAR), _state(_body(target=FAR)), nothing) is nothing

    intent_only = EntityUpdate(entity_id=1, task=TaskUpdate(held_intent_clear=True))
    ended = MCS.end_finished_move(_body(), _state(_body()), intent_only)
    assert _shape(ended) == IDLE and ended.task.held_intent_clear

    walking = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=FAR))
    assert _shape(MCS.end_finished_move(_body(), _state(_body()), walking)) == ("ENTITY_ACT", {}, False, FAR)


# --- a chase that has arrived (divergence 2.362) ---


def _chase(*, mode=MovementMode.PURSUE, reason=None, quarry_at=(11.0, 10.0), quarry_from=(12.0, 10.0), quarry_alive=True, moved=TICK - 1):
    """A hunter at AT holding a chase, and a quarry that stepped from ``quarry_from`` to ``quarry_at`` on tick ``moved``."""
    hunter = _body(reason=reason, target=quarry_at, moved=None)
    hunter = replace(hunter, navigation=replace(hunter.navigation, movement_mode=mode),
                     task=replace(hunter.task, payload={**hunter.task.payload, "target_id": 2}))
    quarry = V2EntityBuilder(2).kind("human").location(*quarry_at).combat(hp=20, max_hp=20, alive=quarry_alive).lifecycle(active=True).build()
    quarry = replace(quarry, navigation=replace(quarry.navigation, last_position=quarry_from, last_moved_tick=moved))
    return AuthoritativeState(tick=TICK, seed=42, world_time=DAY_WORLD_TIME, entities={1: hunter, 2: quarry}, town_center=AT), hunter


@pytest.mark.parametrize("kwargs", [{}, {"mode": MovementMode.INTERCEPT}, {"mode": MovementMode.REPOSITION, "reason": "BRACKETING"}],
                         ids=["pursuit", "intercept", "bracketing"])
def test_a_chase_that_a_step_brought_into_reach_is_brain_work_and_ends_without_a_new_task(kwargs):
    state, hunter = _chase(**kwargs)
    assert MCS.chase_arrived(hunter, state)
    assert [item.work_kind for item in DeterministicScheduler().select_work(state)[0] if item.owner_id == 1] == ["ENTITY_BRAIN"]
    assert _shape(MCS.end_finished_move(hunter, state, EntityUpdate(entity_id=1))) == IDLE


@pytest.mark.parametrize("kwargs", [
    {"quarry_from": (10.0, 11.0)},                                        # it was in reach before the step already
    {"moved": TICK - 2},                                                  # nothing stepped on the previous tick
    {"quarry_at": (13.0, 10.0), "quarry_from": (14.0, 10.0)},             # still out of reach
    {"quarry_alive": False},
    {"mode": MovementMode.RETREAT, "reason": "KITING"},
], ids=["already_in_reach", "no_step", "out_of_reach", "quarry_dead", "kiting"])
def test_no_other_chase_is_woken(kwargs):
    state, hunter = _chase(**kwargs)
    assert not MCS.chase_arrived(hunter, state)


def test_a_quarry_the_hunter_does_not_perceive_wakes_nobody(monkeypatch):
    state, hunter = _chase()
    monkeypatch.setattr(candidate_selector, "perceives", lambda *a, **k: False)
    assert not MCS.chase_arrived(hunter, state)


def test_both_dispatchers_end_the_leg_when_the_decision_issues_no_task(monkeypatch):
    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(lambda *a, **k: EntityUpdate(entity_id=1)))
    body = _body()
    item = WorkItem(owner_id=1, work_id="7:entity_brain:1", work_class=WorkClass.CRITICAL, work_kind="ENTITY_BRAIN", payload=body.task.payload)
    local = LocalSequentialExecutor().execute([item], _state(body), DeterministicRNG(42), PROD_SMALL)[0].update
    views = ConcurrentExecutionAdapter(worker_manager=None)._batch_views(_state(body))  # the shared context the concurrent executor puts in every packet
    packet = WorkerPacket(packet_id="pk", work_id="w", tick=TICK, world_time=DAY_WORLD_TIME, seed=42, work_class=WorkClass.CRITICAL, subject=body,
                          neighbor_view=[], work_kind="ENTITY_BRAIN", payload=body.task.payload, all_entities={1: body},
                          regions=views["regions"], region_list=views["regions_list"], spatial_grid=views["grid"], occupancy_map=views["occ_map"],
                          building_map=views["building_map"], terrain=views["terrain"])
    worker = default_simulation_worker(packet)[0].update

    assert _shape(local) == _shape(worker) == IDLE
