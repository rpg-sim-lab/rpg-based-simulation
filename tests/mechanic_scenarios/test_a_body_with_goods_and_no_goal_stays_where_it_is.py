"""TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN: goods alone move nobody; a goal still moves a carrier.

frontier_living_world with the real kernel and default flags. Each arm prints (-s) its tile, goal, walk target and goods per tick, and how many ticks it stood with no goal."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import pytest

from src.core.models.inventory import ItemStack
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.engine.rest_tile import on_a_door
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, run_scenario, run_with_control
from tests.helpers.staging import at, at_time, pick_body, stage, with_needs
from tests.unit.strategic.experience_fixture import refuse

pytestmark = [pytest.mark.domain("strategic_cognition"), pytest.mark.level("mechanic_scenario")]

SEED = 42
TICKS = 30
IDLE_TICKS = 200  # an idle body is evaluated on its background sweep only
SPOT = (90.0, 50.0)


@lru_cache(maxsize=1)
def _compiled() -> AuthoritativeState:
    return compile_world("frontier_living_world", SEED)


def _alone(body_id: int):
    """Only the subject is in the world: nothing to fight, so what moves it is its own goals."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        return replace(state, entities={body_id: state.entities[body_id]})
    return apply


def _carrying(body_id: int, stacks: int | None):
    """``stacks`` items of wood (None: a full bag); 0 empties the bag."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        slots = max(body.inventory.max_slots, 1)
        count = slots if stacks is None else stacks
        items = [ItemStack(item_id="wood", quantity=1) for _ in range(count)]
        return replace(state, entities={**state.entities, body_id: replace(body, inventory=replace(body.inventory, max_slots=slots, items=items))})
    return apply


def _trace(body_id: int):
    def read(state: AuthoritativeState):
        body = state.entities[body_id]
        project = body.strategic.projects.get(body.strategic.current_project_id or "")
        objective = next((o for o in project.objectives if o.id == project.active_objective_id), None) if project else None
        row = {"tick": state.tick, "tile": body.navigation.position, "goal": project.kind if project else None,
               "goal_target": objective.target_position if objective else None, "walk_target": body.navigation.target,
               "mode": body.navigation.movement_mode, "goods": sum(i.quantity for i in body.inventory.items),
               "adopted": [p.kind for p in body.strategic.projects.values()]}
        print(row)
        return row
    return read


def _no_goal_ticks(label: str, rows) -> int:
    count = sum(1 for row in rows if row["goal"] is None)
    print(f"NO_GOAL {label}: {count} of {len(rows)} ticks")
    return count


def _adopted(rows) -> set:
    return {kind for row in rows for kind in row["adopted"]}


def _steps_off_a_door(world: AuthoritativeState, rows, i: int) -> bool:
    """The walk in row ``i`` was written on a building's door tile and goes a few steps: the body makes room (divergence 2.346)."""
    target = rows[i]["walk_target"]
    first = next(j for j in range(i, -1, -1) if j == 0 or rows[j - 1]["walk_target"] != target)
    x, y = rows[first - 1]["tile"] if first else rows[0]["tile"]
    return on_a_door(world, (int(x), int(y))) and abs(target[0] - x) + abs(target[1] - y) <= 4


def _run(world: AuthoritativeState, body_id: int, ticks: int = TICKS):
    return run_scenario(world, ticks=ticks, seed=SEED, observe=lambda state: None, trace=_trace(body_id))


@pytest.mark.parametrize("species", ["goblin", "human"])
def test_goods_alone_move_nobody(species):
    """The control is the same body with an empty bag: with no need, both stand on the same tiles."""
    body_id = pick_body(_compiled(), species=species)
    spot = SPOT if species == "human" else _compiled().entities[body_id].navigation.position  # the human starts in town; stand it outside
    steps = [_alone(body_id), at(body_id, spot), with_needs(body_id, hunger=0.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME)]

    def check_setup(state: AuthoritativeState, arm: str) -> bool:
        assert bool(state.entities[body_id].inventory.items) is (arm == "treatment")
        x, y = state.entities[body_id].navigation.position
        assert (int(x), int(y)) not in state.town_tiles, "the body must stand outside the town"
        return True

    result = run_with_control(lambda: stage(*steps)(_compiled()), ticks=IDLE_TICKS, seed=SEED, observe=lambda state: None, trace=_trace(body_id),
                              stage_treatment=_carrying(body_id, 1), stage_control=_carrying(body_id, 0), check_setup=check_setup)

    _no_goal_ticks(f"{species} with goods", result.treatment.trace)
    _no_goal_ticks(f"{species} with an empty bag", result.control.trace)
    assert [row["tile"] for row in result.treatment.trace] == [row["tile"] for row in result.control.trace]
    assert not [row for row in result.treatment.trace if row["mode"] == MovementMode.REGROUP]


def test_a_bag_filled_past_half_still_takes_a_body_to_town_by_its_own_goal():
    """Green before and after the removal: it guards the goal that replaces the walk."""
    body_id = pick_body(_compiled(), species="human")
    world = stage(_alone(body_id), at(body_id, SPOT), with_needs(body_id, hunger=0.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME), _carrying(body_id, None))(_compiled())

    rows = _run(world, body_id).trace

    _no_goal_ticks("human with a full bag", rows)
    assert GoalKind.TOWN_RETURN in _adopted(rows)
    town = world.town_center
    last = rows[-1]["tile"]
    assert abs(last[0] - town[0]) + abs(last[1] - town[1]) < abs(SPOT[0] - town[0]) + abs(SPOT[1] - town[1]), "it walks towards the town"


def test_a_carrier_with_a_need_keeps_the_needs_target():
    """Green before and after the removal: it guards a need's own walk."""
    body_id = pick_body(_compiled(), species="human")
    world = stage(_alone(body_id), at(body_id, SPOT), with_needs(body_id, hunger=65.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME), _carrying(body_id, 1))(_compiled())

    rows = _run(world, body_id).trace

    _no_goal_ticks("hungry human with goods", rows)
    assert GoalKind.HUNGER in _adopted(rows)
    aimed = [row for row in rows if row["goal"] == GoalKind.HUNGER and row["goal_target"] is not None and row["walk_target"] is not None]
    assert aimed, "the hunger goal must write a walk, or nothing is shown"
    assert all(row["walk_target"] == row["goal_target"] for row in aimed)


@pytest.mark.parametrize("species", ["goblin", "human"])
def test_a_walk_to_a_town_tile_that_nothing_renews_is_not_held_for_ever(species):
    """A save made before the town walk was removed, or a goal that ended: without a goal no other walk is written in its place but the few steps off a door, and the old target is not held for ever. Only the goblin may keep a reached target, for the one tick after its goal ends (it has land and finishes its
    rounds point; the walk rule clears it the next tick)."""
    body_id = pick_body(_compiled(), species=species)
    start = SPOT if species == "human" else _compiled().entities[body_id].navigation.position
    world = stage(_alone(body_id), at(body_id, start), with_needs(body_id, hunger=0.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME), _carrying(body_id, 1))(_compiled())
    far = max(world.town_tiles, key=lambda t: (abs(t[0] - start[0]) + abs(t[1] - start[1]), t))  # not the nearest tile, so a town walk written anew is seen
    leftover = (float(far[0]), float(far[1]))
    body = world.entities[body_id]
    body = replace(body, navigation=replace(body.navigation, target=leftover, movement_mode=MovementMode.REGROUP))
    world = replace(world, entities={**world.entities, body_id: body})

    rows = _run(world, body_id, ticks=IDLE_TICKS).trace

    _no_goal_ticks(f"{species} with a leftover town target", rows)
    # In the tick a goal ends its own walk is still written; the next tick must have cleared it.
    just_ended = {i for i in range(1, len(rows)) if rows[i - 1]["goal"] is not None and rows[i]["walk_target"] == rows[i - 1]["goal_target"]}
    stray = [i for i, row in enumerate(rows) if row["goal"] is None and row["walk_target"] not in (None, leftover) and i not in just_ended]
    assert all(_steps_off_a_door(world, rows, i) or (species == "goblin" and rows[i]["walk_target"] == rows[i]["tile"] and i - 1 not in stray) for i in stray), [rows[i] for i in stray]
    assert rows[-1]["walk_target"] != leftover or rows[-1]["tile"] == leftover, f"the old target is still held, unreached: {rows[-1]}"


def test_a_body_whose_goal_points_at_a_suppressed_tile_decides_again():
    body_id = pick_body(_compiled(), species="human")
    refused = (100.0, 50.0)
    world = stage(_alone(body_id), at(body_id, SPOT), with_needs(body_id, hunger=65.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME), _carrying(body_id, 1))(_compiled())
    objective = ObjectiveState(id="o_refused", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE, target_position=refused)
    project = ProjectState(id="p_refused", kind=ProjectKind.TRAVEL, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id)
    body = world.entities[body_id]
    body = replace(body, strategic=replace(body.strategic, projects={project.id: project}, current_project_id=project.id))
    body = refuse(body, (int(refused[0]), int(refused[1])), purpose=purpose_of(body), until=world.tick + 1000)
    world = replace(world, entities={**world.entities, body_id: body})

    rows = _run(world, body_id).trace

    assert not [row for row in rows if row["walk_target"] == refused], "a suppressed destination is never written"
    assert any(row["goal"] not in (None, ProjectKind.TRAVEL) for row in rows), "within 30 ticks the body decides again"
    assert any(row["tile"] != SPOT for row in rows), "it is not frozen"
