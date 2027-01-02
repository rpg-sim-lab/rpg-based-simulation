"""A body that trades and dies on one tick leaves its heir what it still holds after the trade, coin and goods, and the world gains and loses nothing (EXCH-02).

One tick of the real kernel with default flags. Four humans and a wolf act on the tick they die of old age: one buys a meal, one buys a bed, one sells ore, one only
stands there, and the wolf eats meat it carries. The control is the same bodies at the same acts with years left to live: they keep what the heirs get in the treatment."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest

from src.core.action_record import ActionTarget, TargetSort
from src.core.species import species_of
from src.core.state import InventoryComponent
from src.core.treasury import total_coin
from tests.helpers.own_yield import without_own_yield
from tests.helpers.act_proposal_scenes import building_of, tuples, with_task
from tests.helpers.entities import stack
from tests.helpers.meal import on_last_tick
from tests.helpers.scenario import Arm, compile_world, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("mechanic_scenario")]

DINER, LODGER, SELLER, IDLER, WOLF = "buys a meal", "buys a bed", "sells ore", "does not trade", "wolf eats its meat"
ACTORS = (DINER, LODGER, SELLER, IDLER, WOLF)


def _scene():
    """The compiled world with only the five actors and one heir of the same kind for each; the ids of (actor, heir) by name follow the order of ACTORS."""
    state = compile_world("frontier_living_world")
    humans = [e for e in state.entities.values() if e.kind == "human"][:8]
    wolves = [e for e in state.entities.values() if species_of(e) == "wolf"][:2]
    inn, shop = (building_of(state, k).position for k in ("inn", "shop"))
    acts = {DINER: ("EAT", (inn[0] + 1, inn[1]), [stack("wood", 2)], 80.0), LODGER: ("REST", inn, [stack("wood", 2)], 0.0),
            SELLER: ("SELL", shop, [stack("iron_ore", 3), stack("wood", 2)], 0.0), IDLER: (None, (shop[0] + 9, shop[1] + 9), [stack("wood", 2)], 0.0),
            WOLF: ("EAT", None, [stack("raw_meat", 2), stack("wood", 2)], 85.0)}
    bodies = {}
    for i, name in enumerate(ACTORS):
        actor, heir = (wolves[0], wolves[1]) if name == WOLF else (humans[2 * i], humans[2 * i + 1])
        action, place, items, hunger = acts[name]
        place = place or actor.navigation.position
        actor = replace(tuples(actor), inventory=InventoryComponent(gold=20, items=items), biological=replace(actor.biological, hunger=hunger),
                        navigation=replace(actor.navigation, position=(float(place[0]), float(place[1])), target=None, path=[], lodged_in=None),
                        lifecycle=replace(actor.lifecycle, heir_entity_id=heir.id))
        if name == DINER:  # a meal takes the ticks of the ``eat`` row: both eaters are on its last one
            actor = on_last_tick(state, actor, ActionTarget(TargetSort.BUILDING, building_of(state, "inn").id))
        elif name == WOLF:
            actor = on_last_tick(state, actor, ActionTarget(TargetSort.SELF, actor.id))
        elif action:
            actor = with_task(actor, {"action": action})
        bodies[actor.id] = actor
        bodies[heir.id] = replace(tuples(heir), inventory=InventoryComponent(), biological=replace(heir.biological, hunger=0.0))
    return replace(state, entities=bodies)


def _names(state):
    """(actor id, heir id) by the actor's name, from the staged pairs."""
    return dict(zip(ACTORS, ((i, e.lifecycle.heir_entity_id) for i, e in state.entities.items() if e.lifecycle.heir_entity_id is not None)))


def _old(state):
    return replace(state, entities={i: replace(e, lifecycle=replace(e.lifecycle, age_ticks=e.lifecycle.max_age_ticks)) if e.lifecycle.heir_entity_id is not None else e
                                    for i, e in state.entities.items()})


def _check_setup(state, arm: Arm) -> bool:
    pairs = _names(state)
    assert set(pairs) == set(ACTORS) and len(state.entities) == 2 * len(ACTORS), "the five actors and their heirs, nobody else"
    for name, (actor, heir) in pairs.items():
        body = state.entities[actor]
        assert body.inventory.gold == 20 and state.entities[heir].inventory == InventoryComponent(), name
        assert (body.lifecycle.age_ticks >= body.lifecycle.max_age_ticks) is (arm == "treatment"), f"{name} dies on this tick in the treatment only"
        assert species_of(body) == species_of(state.entities[heir]) == ("wolf" if name == WOLF else "human"), name
    return True


def _holds(body):
    return body.inventory.gold, {s.item_id: s.quantity for s in body.inventory.items}


def _world_items(state):
    holders = [x.inventory.items for d in (state.entities, state.buildings) for x in d.values()] + [c.items for c in state.corpses.values()] \
        + [g.stack() for g in state.ground_items.values()]
    count: Counter = Counter()
    for items in holders:
        for s in items:
            count[s.item_id] += s.quantity
    return count


def test_the_heir_gets_what_is_left_after_the_trades_of_the_death_tick():
    run = run_with_control(_scene, ticks=1, stage_treatment=_old, observe=_names, check_setup=_check_setup)
    dead, alive, before = run.treatment.final_state, run.control.final_state, run.treatment.initial_state
    pairs = run.control.observed
    assert set(pairs) == set(ACTORS)
    left = {name: _holds(alive.entities[actor]) for name, (actor, _heir) in pairs.items()}
    assert [left[n][0] for n in (DINER, LODGER, IDLER, WOLF)] == [15, 10, 20, 20], "the control must really pay for the meal and the bed"
    assert left[SELLER][0] > 20 and "iron_ore" not in left[SELLER][1], "the control must really sell its ore"
    assert left[WOLF][1] == {"raw_meat": 1, "wood": 2}, "the control wolf must really eat one piece"

    for name, (actor, heir) in pairs.items():
        assert not dead.entities[actor].lifecycle.active and alive.entities[actor].lifecycle.active, name
        assert _holds(dead.entities[heir]) == left[name], name
        assert _holds(dead.entities[actor]) == (0, {}), name
    assert sorted(c.original_entity_id for c in dead.corpses.values()) == sorted(actor for actor, _heir in pairs.values()), "one corpse per dead actor"
    for corpse in dead.corpses.values():
        rest = without_own_yield(corpse.items, dead.entities[corpse.original_entity_id])
        assert corpse.gold == 0 and set(rest) <= {"raw_meat"}, "the heir took everything: the corpse holds its own meat and materials only"
    eaten = Counter({"raw_meat": 1})
    for arm in (run.treatment, run.control):
        assert total_coin(arm.final_state) == total_coin(before)
    from_the_bodies: Counter = Counter()
    for corpse in dead.corpses.values():  # new goods: the dead bodies' own meat and materials
        from_the_bodies.update({s.item_id: s.quantity for s in corpse.items})
    assert _world_items(alive) == _world_items(dead) - from_the_bodies == _world_items(before) - eaten
