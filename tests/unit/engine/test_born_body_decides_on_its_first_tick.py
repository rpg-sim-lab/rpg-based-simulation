"""A body born into the world makes its first decision on the first tick it exists (ch04 scheduling).

TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS (designer ruling R2). The "ten ticks" are not a newborn
exception: an idle body decides only when (tick + id) % cadence == 0, so a newborn waited 0..9 ticks for its first decision. AGENCY-07 is
unchanged (R1): the wake changes WHEN the first decision runs, never WHAT it decides.

Expectations (written before the first run):
1. born at t (birth_tick = t, parent set): scheduled for ENTITY_BRAIN at t + 1 for EVERY id residue 0-9; at t + 2 only on its own residue; readiness 0 does not block it.
2. controls: a world-generated body (birth_tick 0, no parent) is not woken at tick 1; a body with birth_tick 0 and a parent IS woken at tick 1 (the rule keys on the two typed
   fields, and the parent marks a born body; it is a fixture or carried body that says it was born at 0); a born body holding an action payload is not interrupted; a born
   body on the wake tick is woken once, not on the next tick unless its residue says so.
3. decision: a woken newborn that was struck by a hostile whose own range covers the distance (so it is engaged) holds FLEE_THREAT in its first decision, given a way out,
   for an id on the cadence and one 9 off. Mutant: with the rule removed, the 9-off id is not scheduled at t + 1.
4. AGENCY-07 negative: the same newborn with a hostile that has not struck it, or one that struck it and is now out of its own range and beyond the engaged distance, does not flee.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.cadence import SystemCadence
from src.engine.policy import GovernorPolicy
from src.engine.scheduler import DeterministicScheduler
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.clock import DAY_WORLD_TIME

BIRTH = 120          # the tick a birth is stamped; the body first exists in state 121
CADENCE = 10
POLICY = GovernorPolicy(system_cadence=SystemCadence(strategic_intelligence=CADENCE))
HOSTILE_ID = 99


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _body(eid, *, birth_tick=BIRTH, parent=7, readiness=100.0, pos=(0.0, 0.0), drive="cautious_commoner"):
    e = (V2EntityBuilder(eid).kind("goblin").location(float(pos[0]), float(pos[1]))
         .identity(faction=Faction.MONSTER_HORDE)
         .combat(hp=40, max_hp=40, alive=True, tactical_role="VANGUARD", readiness=readiness)
         .lifecycle(active=True, birth_tick=birth_tick, parent_a_entity_id=parent).build())
    if drive:
        e = replace(e, identity=replace(e.identity, properties={**(e.identity.properties or {}), "drive_profile_id": drive}))
    return e


def _hostile(pos, attack_range=1):
    return (V2EntityBuilder(HOSTILE_ID).kind("human").location(float(pos[0]), float(pos[1]))
            .identity(faction=Faction.HERO_GUILD)
            .combat(hp=100, max_hp=100, alive=True, tactical_role="VANGUARD", readiness=100.0, attack_range=attack_range)
            .lifecycle(active=True).build())


def _scheduled(entity, tick):
    state = AuthoritativeState(tick=tick, seed=1, world_time=DAY_WORLD_TIME, entities={entity.id: entity})
    items, _ = DeterministicScheduler().select_work(state, POLICY)
    return any(i.owner_id == entity.id and i.work_kind == "ENTITY_BRAIN" for i in items)


# --- 1. the wake -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("eid", range(1, 11))
def test_a_born_body_is_scheduled_for_its_brain_on_the_tick_after_its_birth_for_every_id_residue(eid):
    assert _scheduled(_body(eid), BIRTH + 1)


@pytest.mark.parametrize("eid", range(1, 11))
def test_a_born_body_is_scheduled_on_the_tick_after_that_only_on_its_own_residue(eid):
    assert _scheduled(_body(eid), BIRTH + 2) == ((BIRTH + 2 + eid) % CADENCE == 0)


def test_readiness_zero_does_not_block_the_first_decision():
    """Thinking is free (COMB-266): only actions and moves need readiness."""
    assert _scheduled(_body(3, readiness=0.0), BIRTH + 1)


# --- 2. controls -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("eid", range(1, 11))
def test_a_world_generated_body_is_not_woken_at_tick_one(eid):
    """birth_tick 0 and no parent: the world start is unchanged. Only its own residue schedules it."""
    body = _body(eid, birth_tick=0, parent=None)
    assert _scheduled(body, 1) == ((1 + eid) % CADENCE == 0)


@pytest.mark.parametrize("eid", range(1, 11))
def test_a_body_with_birth_tick_zero_and_a_parent_is_woken_at_tick_one(eid):
    """The rule keys on the typed fields: birth_tick + 1 and a parent. A fixture or carried body that says 'born at 0 to a parent' is woken once at tick 1.
    That is the stated meaning of the fields, not a second guard on the parent test: a body with no parent is never woken by this rule (the control above)."""
    assert _scheduled(_body(eid, birth_tick=0, parent=7), 1)


def test_a_born_body_holding_an_action_is_not_interrupted():
    body = _body(3)
    body = replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": HOSTILE_ID}))
    assert not _scheduled(body, BIRTH + 1)


def test_a_born_body_is_not_woken_on_other_ticks_beyond_its_cadence():
    eid = 1  # residue: (tick + 1) % 10 == 0 at ticks 129, 139
    ticks = [t for t in range(BIRTH + 1, BIRTH + 1 + 2 * CADENCE) if _scheduled(_body(eid), t)]
    assert ticks == [BIRTH + 1, 129, 139]


# --- 3 and 4. the decision --------------------------------------------------------------------------------------

def _struck(subject, tick):
    """The subject felt a hit from the hostile at ``tick`` (the typed hit record: observable). A present-threat term (AGENCY-07)."""
    return replace(subject, combat=replace(subject.combat, last_hit_tick=tick, last_hit_attackers=(HOSTILE_ID,)))


def _first_decision(subject, hostile):
    """What the first scheduled decision of the body is: the state at BIRTH + 1, the scheduler, then the tactical decision. None if not scheduled."""
    region = RegionState(id="field", name="Field", bounds=(-20, -20, 20, 20))  # a way out: with none a flight bids nothing
    state = AuthoritativeState(tick=BIRTH + 1, seed=1, world_time=DAY_WORLD_TIME, entities={subject.id: subject, hostile.id: hostile}, regions={"field": region})
    items, _ = DeterministicScheduler().select_work(state, POLICY)
    if not any(i.owner_id == subject.id and i.work_kind == "ENTITY_BRAIN" for i in items):
        return None
    update = TacticalDecisionSystem.evaluate_entity_intent(state, subject)
    payload = (update.task.payload_set or {}) if update is not None and update.task is not None else {}
    return payload.get("reason")


# (BIRTH + 1 + id) % 10 == 0 for id 9 (its cadence turn is that tick); id 1 is 9 ticks off (its turn comes at BIRTH + 9)
ON_CADENCE, NINE_OFF = 9, 1


@pytest.mark.parametrize("eid", [ON_CADENCE, NINE_OFF])
def test_a_newborn_with_a_present_threat_holds_a_flight_at_its_first_decision(eid):
    assert (BIRTH + 1 + ON_CADENCE) % CADENCE == 0 and (BIRTH + 1 + NINE_OFF) % CADENCE == 2
    subject = _struck(_body(eid), BIRTH + 1)
    assert _first_decision(subject, _hostile((8.0, 0.0), attack_range=8)) == "FLEE_THREAT"


def test_mutant_without_the_rule_the_nine_off_newborn_is_not_scheduled_at_its_first_tick(monkeypatch):
    monkeypatch.setattr(DeterministicScheduler, "_is_first_decision_of_a_born_body", staticmethod(lambda ent, state, work_kind: False))
    subject = _struck(_body(NINE_OFF), BIRTH + 1)
    assert _first_decision(subject, _hostile((8.0, 0.0), attack_range=8)) is None
    # the on-cadence id still decides: the rule changes WHEN, only for the body whose turn was not due
    assert _first_decision(_struck(_body(ON_CADENCE), BIRTH + 1), _hostile((8.0, 0.0), attack_range=8)) == "FLEE_THREAT"


@pytest.mark.parametrize("eid", [ON_CADENCE, NINE_OFF])
def test_agency_07_a_newborn_with_no_present_threat_does_not_flee_at_its_first_decision(eid):
    """A distant hostile that has not struck it, unhurt, not stronger: perceived, but no term. It decides, and it does not flee."""
    reason = _first_decision(_body(eid), _hostile((8.0, 0.0), attack_range=8))
    assert reason != "FLEE_THREAT"


@pytest.mark.parametrize("eid", [ON_CADENCE, NINE_OFF])
def test_a_newborn_struck_by_a_hitter_now_out_of_reach_does_not_flee(eid):
    """The hitter's own range (1) does not cover the eight tiles, nor is it within the engaged distance: the old blow holds nobody."""
    assert _scheduled(_struck(_body(eid), BIRTH + 1), BIRTH + 1)
    assert _first_decision(_struck(_body(eid), BIRTH + 1), _hostile((8.0, 0.0))) != "FLEE_THREAT"
