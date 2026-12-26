"""A newborn's first decision runs on the first tick it exists, through the real Kernel (ch04 scheduling; designer ruling R2).

TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS. Scenario: a compiled world, its entities replaced by one newborn (born at BIRTH,
a parent set, a cautious drive) and one hostile that never acts (readiness 0), at DAY. The arena's region is enlarged so there is room to leave
(one row keeps the small arena: with no room to leave, the struck newborn holds a strike). The state tick is BIRTH + 1: the first tick the body exists. One `tick_once`.
The two ids differ in their cadence turn: (BIRTH + 1 + id) % 10 == 0 for ON_CADENCE (its turn is due), not for OFF_CADENCE (its turn is 8 ticks away).

Expectations (written before the first run):
- struck by the hostile (a present-threat term): BOTH ids hold FLEE_THREAT in the state after the first tick.
- not struck, unhurt, not outmatched (no term; AGENCY-07): NEITHER id flees at its first decision.
- mutant: with the rule dropped, the OFF_CADENCE id does not flee after its first tick (it has not decided), while the ON_CADENCE id still does.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.held_intent import HeldAction
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.scheduler import DeterministicScheduler
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED, compile_world
from tests.mechanic_scenarios.test_conflict04_fighter_holds_between_blows import assert_room_to_leave, with_room_to_leave

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
BIRTH = 120
HOSTILE_ID = 99
ON_CADENCE, OFF_CADENCE = 29, 21   # (121 + 29) % 10 == 0; (121 + 21) % 10 == 2
RETREAT = "FLEE_THREAT"


def _newborn(eid, *, struck):
    e = (V2EntityBuilder(eid).kind("goblin").location(1.0, 1.0).identity(faction=Faction.MONSTER_HORDE)
         .combat(hp=40, max_hp=40, alive=True, tactical_role="VANGUARD", readiness=100.0)
         .lifecycle(active=True, birth_tick=BIRTH, parent_a_entity_id=7).build())
    e = replace(e, identity=replace(e.identity, properties={**(e.identity.properties or {}), "drive_profile_id": "cautious_commoner"}))
    if struck:
        e = replace(e, combat=replace(e.combat, last_hit_tick=BIRTH + 1, last_hit_attackers=(HOSTILE_ID,)))
    return e


def _hostile():
    e = (V2EntityBuilder(HOSTILE_ID).kind("human").location(1.0, 3.0).identity(faction=Faction.HERO_GUILD)
         .combat(hp=40, max_hp=40, alive=True, tactical_role="VANGUARD", readiness=0.0).lifecycle(active=True).build())
    return replace(e, combat=replace(e.combat, readiness_speed=0.0), task=TaskComponent(work_kind="ENTITY_ACT", payload={}))


def _first_tick(eid, *, struck, roomy=True):
    """The newborn's state after the first tick it exists."""
    base = compile_world(WORLD_ID)
    if roomy:
        base = with_room_to_leave(base)
    state = replace(base, tick=BIRTH + 1, world_time=DAY_WORLD_TIME, entities={eid: _newborn(eid, struck=struck), HOSTILE_ID: _hostile()},
                    feature_flags={**(base.feature_flags or {}), "ENABLE_COMBAT_ENGAGEMENT": "OFF"})
    if roomy and struck:
        assert_room_to_leave(state, eid, HOSTILE_ID)
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(DEFAULT_SEED),
                    flags={**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    try:
        kernel.tick_once()
        return kernel._state.entities[eid]
    finally:
        kernel.shutdown()


def _first_tick_reason(eid, *, struck):
    return _first_tick(eid, struck=struck).task.payload.get("reason")


@pytest.mark.parametrize("eid", [ON_CADENCE, OFF_CADENCE])
def test_a_struck_newborn_holds_a_flight_in_the_state_after_its_first_tick(eid):
    assert _first_tick_reason(eid, struck=True) == RETREAT


@pytest.mark.parametrize("eid", [ON_CADENCE, OFF_CADENCE])
def test_agency_07_an_unstruck_unhurt_newborn_does_not_flee_at_its_first_decision(eid):
    assert _first_tick_reason(eid, struck=False) != RETREAT


@pytest.mark.parametrize("eid", [ON_CADENCE, OFF_CADENCE])
def test_a_struck_newborn_with_no_room_to_leave_holds_a_strike(eid, record_property):
    """A cornered child may strike back (designer ruling 2026-12-26); the winning action is also recorded."""
    body = _first_tick(eid, struck=True, roomy=False)
    held = body.task.held_intent
    seen = (f"newborn {eid}: held={None if held is None else held.action} work_kind={body.task.work_kind} "
            f"action={body.task.payload.get('action')} reason={body.task.payload.get('reason')}")
    record_property("winning_action", seen)
    print(seen)
    assert held is not None and held.action is HeldAction.STRIKE, seen


def test_mutant_without_the_rule_the_off_cadence_newborn_has_not_decided_after_its_first_tick(monkeypatch):
    assert _first_tick_reason(OFF_CADENCE, struck=True) == RETREAT, "the claim below can fail: with the rule it has decided"
    monkeypatch.setattr(DeterministicScheduler, "_is_first_decision_of_a_born_body", staticmethod(lambda ent, state, work_kind: False))
    assert _first_tick_reason(OFF_CADENCE, struck=True) != RETREAT
    assert _first_tick_reason(ON_CADENCE, struck=True) == RETREAT
