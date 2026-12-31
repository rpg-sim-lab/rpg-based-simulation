"""A body that cannot carry the newest item on a tile still takes what it can carry there
(TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE).

One body stands on a tile whose newest item is wood. Under it lies one other thing: an older stack of iron ore, a purse of 7 coin, or a corpse holding 3 coin.
In the treatment its one bag slot is full of iron ore, so what lies under fits and the wood does not; in the control the bag has room, and the body takes the
wood as it did before. That is the only difference. Before the fix the tile offered the wood only, so the full body took nothing.

The body's plan leads to this tile and it has arrived. Its own decision asks for the first thing it can take there (tactical_objective.py), on its turn, and the
action step takes it. The run stops at the first thing gone from the tile.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import CorpseState, GroundItemState, InventoryComponent
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.core.treasury import total_coin
from tests.helpers.act_proposal_scenes import tuples
from tests.helpers.entities import stack
from tests.helpers.scenario import Arm, compile_world, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("mechanic_scenario")]

PURSE, ORE, WOOD, CORPSE = 1000998, 501, 502, 1000999
PURSE_COIN, CORPSE_COIN = 7, 3
#: A body's turn comes when (tick + id) is a multiple of this.
TURN = 10


def _bound_for(body, tile):
    """The body holds a plan whose one objective is this tile."""
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=f"{tile[0]},{tile[1]}", target_position=tile,
                               status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.CURIOSITY, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1", score=20.0)
    return replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _scene(kind: str, under: str):
    state = compile_world("frontier_living_world")
    body = tuples(next(e for e in state.entities.values() if e.kind == kind and e.navigation.lodged_in is None))
    tile = (float(int(body.navigation.position[0])), float(int(body.navigation.position[1])))
    body = replace(body, navigation=replace(body.navigation, position=tile, target=tile, path=[], lodged_in=None),
                   biological=replace(body.biological, hunger=0.0))
    body = _bound_for(body, tile)
    ground = {WOOD: GroundItemState(id=WOOD, item_id="wood", quantity=1, position=tile, dropped_tick=3)}
    corpses = {}
    if under == "older item":
        ground[ORE] = GroundItemState(id=ORE, item_id="iron_ore", quantity=2, position=tile, dropped_tick=2)
    elif under == "purse":
        ground[PURSE] = GroundItemState(id=PURSE, item_id="", quantity=0, position=tile, gold=PURSE_COIN, dropped_tick=1)
    else:
        corpses[CORPSE] = CorpseState(id=CORPSE, original_entity_id=999, position=tile, items=[], decay_tick=10_000, gold=CORPSE_COIN)
    return replace(state, entities={body.id: body}, ground_items=ground, corpses=corpses, resource_nodes={})


def _with_bag(room: bool):
    def stage(state):
        own = [stack("iron_ore", 1)]
        bag = InventoryComponent(items=own) if room else InventoryComponent(items=own, max_slots=1)
        return replace(state, entities={i: replace(e, inventory=bag) for i, e in state.entities.items()})
    return stage


def _check(state, arm: Arm) -> bool:
    (body,) = state.entities.values()
    assert body.navigation.position == body.navigation.target == state.ground_items[WOOD].position, "the body stands on the tile"
    assert len(state.ground_items) + len(state.corpses) == 2, "the wood and one thing under it"
    assert body.action is None and body.task.payload.get("action") != "INTERACT", "it has yet to begin"
    assert body.inventory.max_slots - len(body.inventory.items) == (15 if arm == "control" else 0), "no free slot in the treatment only"
    return True


def _started(state):
    """The tick the body's action started in, or None."""
    (body,) = state.entities.values()
    return None if body.action is None else body.action.since_tick


def _one_thing_gone(state) -> bool:
    return len(state.ground_items) + len(state.corpses) < 2


def _took(run):
    """(stacks, coin gained, ground item ids left, corpse ids left) at the first thing gone."""
    body = run.observed
    held = run.final_state.entities[body].inventory
    gained = held.gold - run.initial_state.entities[body].inventory.gold
    return sorted((s.item_id, s.quantity) for s in held.items), gained, set(run.final_state.ground_items), set(run.final_state.corpses)


@pytest.mark.parametrize("kind", ["human", "wolf"])
@pytest.mark.parametrize(("under", "full_body_takes"), [
    ("older item", ([("iron_ore", 3)], 0, {WOOD}, set())),
    ("purse", ([("iron_ore", 1)], PURSE_COIN, {WOOD}, set())),
    ("corpse", ([("iron_ore", 1)], CORPSE_COIN, {WOOD}, set())),
])
def test_a_body_takes_what_lies_under_an_item_it_cannot_carry(kind, under, full_body_takes):
    run = run_with_control(lambda: _scene(kind, under), ticks=3 * TURN, observe=lambda s: next(iter(s.entities)), stage_treatment=_with_bag(False),
                           stage_control=_with_bag(True), check_setup=_check, trace=_started, until=_one_thing_gone)
    for arm in (run.treatment, run.control):
        assert total_coin(arm.final_state) == total_coin(arm.initial_state)
        since = next(t for t in arm.trace if t is not None)
        assert since - arm.initial_state.tick == -(arm.initial_state.tick + arm.observed) % TURN, "it asks on its first turn after arriving"

    stacks, gained, ground, _ = _took(run.control)
    assert (stacks, gained, WOOD in ground) == ([("iron_ore", 1), ("wood", 1)], 0, False), "with room the body takes the wood"
    assert _took(run.treatment) == full_body_takes
