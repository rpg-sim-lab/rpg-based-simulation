"""A hit wakes a sleeper (owner #1093 7652092887; TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE): one stimulus of the interruption rule, true on the one tick after a hit that took health."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, TaskComponent
from src.engine.cadence import SystemCadence
from src.engine.policy import GovernorPolicy
from src.engine.scheduler import NEED_WAKE_CADENCE, DeterministicScheduler
from src.engine.sleep_debt import COLLAPSE_FLAG, COLLAPSE_LINE
from src.engine.tactical import TacticalDecisionSystem


def _sleeper(kind="hero", debt=60.0, hit_at=None, collapse=False, eid=1):
    body = (V2EntityBuilder(eid).kind(kind).location(10.0, 10.0).combat(hp=80, max_hp=100, readiness=100.0, alive=True).lifecycle(active=True)
            .biological(hunger=0.0, sleep_debt=debt).build())
    payload = {"action": "SLEEP", **({COLLAPSE_FLAG: True} if collapse else {})}
    return replace(body, combat=replace(body.combat, last_hit_tick=hit_at), task=TaskComponent(work_kind="ENTITY_ACT", payload=payload))


def _brain_ticks(body, ticks, others=()):
    policy = GovernorPolicy(system_cadence=SystemCadence(strategic_intelligence=NEED_WAKE_CADENCE))
    woken = []
    for tick in ticks:
        state = AuthoritativeState(tick=tick, seed=1, entities={e.id: e for e in (body, *others)})
        items, _ = DeterministicScheduler().select_work(state, policy)
        if any(i.owner_id == body.id and i.work_kind == "ENTITY_BRAIN" for i in items):
            woken.append(tick)
    return woken


@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_a_hit_wakes_on_the_next_tick_once_whatever_the_cadence_turn(kind):
    for hit_at in range(20, 20 + NEED_WAKE_CADENCE):  # every offset against the body's cadence turn
        assert _brain_ticks(_sleeper(kind=kind, hit_at=hit_at), range(hit_at - 3, hit_at + 4)) == [hit_at + 1, hit_at + 2]   # the check tick and the one after


def test_a_sleeper_with_no_hit_on_record_is_not_woken_by_a_hostile_beside_it():
    wolf = (V2EntityBuilder(2).kind("wolf").location(11.0, 10.0).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())
    assert _brain_ticks(_sleeper(), range(1, 1 + 3 * NEED_WAKE_CADENCE), others=(wolf,)) == []


def test_a_collapsed_body_is_woken_too_and_at_the_collapse_line_it_collapses_again():
    body = _sleeper(debt=COLLAPSE_LINE + 1.0, hit_at=20, collapse=True)
    assert _brain_ticks(body, range(18, 24)) == [21, 22]
    state = AuthoritativeState(tick=21, seed=1, entities={1: body})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, body)
    assert update.task.payload_set["action"] == "SLEEP" and update.task.payload_set[COLLAPSE_FLAG]
