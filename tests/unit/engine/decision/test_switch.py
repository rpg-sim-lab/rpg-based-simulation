"""What the tactical pass does around the scored brain's comparison (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, step 2.3):
the one exit that writes the held intent and ends a decided task, what a carry-on step may not do, and the held swing at reach."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, TaskUpdate
from src.engine.tactical import _carried_on, _leave
from src.engine.tactical_hold import held_swing_update
from tests.helpers.clock import DAY_WORLD_TIME

FOE_ID = 2


def _swinging():
    body = V2EntityBuilder(1).kind("hero").location(0.0, 0.0).identity(faction=Faction.HERO_GUILD).combat(hp=100, max_hp=100, alive=True).build()
    held = HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (FOE_ID,)), 5)
    return replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": FOE_ID}, held_intent=held))


def test_an_update_with_no_task_ends_a_held_swing_and_clears_the_intent():
    update = _leave(_swinging(), EntityUpdate(entity_id=1), 9)
    assert (update.task.work_kind_set, update.task.payload_set, update.task.held_intent_clear) == ("ENTITY_ACT", {}, True)
    assert update.navigation.target_clear


@pytest.mark.parametrize("action, under_danger", [("ATTACK", False), ("SKILL", False), ("EAT", True)])
def test_a_carry_on_step_never_swings_nor_eats_under_danger(action, under_danger):
    step = EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": action, "target_id": FOE_ID}))
    assert _carried_on(_swinging(), step, under_danger, 9).task.payload_set == {}


def test_a_carry_on_meal_at_no_danger_is_held_as_eating_here():
    step = EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "EAT", "target_id": 7}))
    held = _carried_on(_swinging(), step, False, 9).task.held_intent_set
    assert (held.action, held.subject.kind, held.subject.ids, held.since_tick) == (HeldAction.EAT_HERE, SubjectKind.PLACE, (7,), 9)


def test_an_unready_archer_holds_its_swing_at_range_instead_of_stepping():
    archer = V2EntityBuilder(1).kind("hero").location(0.0, 0.0).identity(faction=Faction.HERO_GUILD).combat(hp=100, max_hp=100, alive=True, readiness=10.0).build()
    archer = replace(archer, combat=replace(archer.combat, range=6))
    foe = V2EntityBuilder(FOE_ID).kind("monster").location(5.0, 0.0).identity(faction=Faction.MONSTER_HORDE).combat(hp=100, max_hp=100, alive=True).build()
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=9, seed=1, entities={1: archer, FOE_ID: foe})
    held = held_swing_update(state, archer, foe, None, {})
    assert held.task.payload_set["reason"] == "HOLD_BETWEEN_BLOWS" and held.navigation.target_clear
