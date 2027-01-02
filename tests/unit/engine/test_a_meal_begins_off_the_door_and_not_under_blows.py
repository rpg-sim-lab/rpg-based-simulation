"""TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME: food and gear of the bag are taken up off a door tile, and no meal begins under blows.

One inn at (20, 20). The body stands on its north door (20, 19); the tile it steps to is then (20, 18).
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.busy import STEP_OFF_DOOR
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, BuildingState, CorpseState, TaskComponent
from src.engine.tactical import TacticalDecisionSystem

INN = 10
DOOR, CLEAR, ASIDE = (20, 19), (20, 10), (20.0, 18.0)


def _body(at, *items, eid=1, kind="human", hunger=90.0, weapon=False):
    body = V2EntityBuilder(eid).kind(kind).location(float(at[0]), float(at[1])).combat(hp=100, max_hp=100, alive=True).lifecycle(active=True).build()
    stacks = [ItemStack(item, 1) for item in items]
    return replace(body, biological=replace(body.biological, hunger=hunger), inventory=replace(body.inventory, items=stacks))


def _decide(body, *others, corpses=None):
    state = AuthoritativeState(tick=500, seed=1, entities={b.id: b for b in (body, *others)},
                               buildings={INN: BuildingState(id=INN, kind="inn", position=(20.0, 20.0), beds=1)}, corpses=corpses or {})
    return TacticalDecisionSystem.evaluate_entity_intent(state, body)


def _action(update):
    return None if update.task is None else (update.task.payload_set or {}).get("action")


def _walk(update):
    return None if update.navigation is None else update.navigation.target_set


@pytest.mark.parametrize("item,action", [("wild_berries", "EAT"), ("iron_sword", "EQUIP")])
def test_food_and_gear_of_the_bag_are_taken_up_off_the_door(item, action):
    on_door = _decide(_body(DOOR, item))
    clear = _decide(_body(CLEAR, item))

    assert _walk(on_door) == ASIDE and _action(on_door) is None
    assert _action(clear) == action and _walk(clear) is None


@pytest.mark.parametrize("item", ["wild_berries", "iron_sword"])
def test_the_walk_off_the_door_ends_a_held_request_to_gather(item):
    """A busy body does not walk: the step off the door replaces the request with a held walk, or the body gathers in place and never eats."""
    body = _body(DOOR, item)
    held = replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "INTERACT", "target_id": 60}))

    update = _decide(held)

    assert _walk(update) == ASIDE
    assert update.task.work_kind_set == "ENTITY_MOVE" and update.task.payload_set == {"target_position": ASIDE, "reason": STEP_OFF_DOOR}


def test_a_meal_at_a_corpse_is_eaten_on_the_door():
    corpse = CorpseState(id=50, original_entity_id=99, position=(20.0, 19.0), items=[ItemStack("wild_berries", 1)], decay_tick=900)

    update = _decide(_body(DOOR), corpses={50: corpse})

    assert _action(update) == "EAT" and _walk(update) is None


def _hit_by(body, hostile_id):
    return replace(body, combat=replace(body.combat, last_hit_tick=499, last_hit_attackers=(hostile_id,)))


def test_no_meal_is_begun_under_blows():
    wolf = _body((21, 10), eid=2, kind="wolf", hunger=0.0)

    struck = _decide(_hit_by(_body(CLEAR, "wild_berries"), 2), wolf)
    alone = _decide(_body(CLEAR, "wild_berries"))

    assert _action(struck) != "EAT"
    assert _action(alone) == "EAT"

