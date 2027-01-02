"""A hunt whose quarry cannot be reached ends, and the hunter takes its next way to food (ch04 "Hunting"; the give-up memory, divergence 2.220).

Each scene runs the real kernel: one hungry meat eater, small game walled in on all eight sides, by day. The control leaves the ring one opening.
"""
from __future__ import annotations

from dataclasses import replace
from typing import List, Optional, Tuple

import pytest

from src.ai.goals.opening_steps import hunger_ranked_body
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import SEARCH_TARGET_ID, ProjectEnd, ProjectStatus
from src.engine.starvation import STARVING_LINE
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("mechanic_scenario"), pytest.mark.usefixtures("blows_land_at_once")]

HUNTER, WALLED, OPEN = 1, 2, 3
AT = (40.0, 40.0)
WALLED_AT = (48.0, 40.0)
OPEN_AT = (31.0, 40.0)
FAR_TOWN = (200.0, 40.0)
TICKS = 600


def _body(body_id: int, pos: Tuple[float, float], kind: str, faction: str, archetype: str, *, hp: int, atk: int, hunger: float = 0.0) -> EntityState:
    body = make_entity(body_id, kind=kind, pos=pos, hp=hp, max_hp=hp, atk=atk, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return replace(body, biological=replace(body.biological, hunger=hunger))


def _game(body_id: int, pos: Tuple[float, float]) -> EntityState:
    return _body(body_id, pos, "small_plant_eater", "wild_fauna", "wild_small_plant_eater", hp=20, atk=1)


def _world(*, opening: bool = False, second: bool = False, hunger: float = 65.0) -> AuthoritativeState:
    wolf = _body(HUNTER, AT, "wolf", "wild_beast_pack", "hungry_wolf", hp=300, atk=20, hunger=hunger)
    bodies = [wolf, _game(WALLED, WALLED_AT)] + ([_game(OPEN, OPEN_AT)] if second else [])
    x, y = int(WALLED_AT[0]), int(WALLED_AT[1])
    ring = {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - {(x, y)}
    if opening:
        ring -= {(x - 1, y)}
    state = make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME, town_center=FAR_TOWN)
    wild = RegionState(id="wild", name="wild", bounds=(0, 0, 100, 80), kind="WILDERNESS")
    return replace(state, regions={wild.id: wild}, blocked_tiles=ring)


def _step(hunter: EntityState) -> Tuple[Optional[int], Optional[str]]:
    """(the quarry of the hunter's current step, the step's target text), both None with no current project."""
    project = hunter.strategic.projects.get(hunter.strategic.current_project_id or "")
    objective = None if project is None else next((o for o in project.objectives if o.id == project.active_objective_id), None)
    return (None, None) if objective is None else (objective.target_entity_id, objective.target)


def _row(state: AuthoritativeState):
    return (*_step(state.entities[HUNTER]), state.entities[HUNTER].navigation.position)


def _ends(state: AuthoritativeState) -> List[ProjectEnd]:
    return [p.ended_by for p in state.entities[HUNTER].strategic.projects.values() if p.status == ProjectStatus.ABANDONED]


def _run(state: AuthoritativeState, ticks: int = TICKS, until=None):
    return run_scenario(state, ticks=ticks, observe=_row, trace=_row, until=until)


def test_a_wolf_leaves_walled_in_prey_and_searches_on():
    run = _run(_world())

    assert any(quarry == WALLED for quarry, _, _ in run.trace), "setup: the wolf set out for the walled prey"
    assert ProjectEnd.QUARRY_UNREACHABLE in _ends(run.final_state), _ends(run.final_state)
    late = run.trace[200:]
    assert sum(1 for quarry, _, _ in late if quarry == WALLED) < 50, late
    assert any(target == SEARCH_TARGET_ID for _, target, _ in run.trace), run.trace
    assert len({at for _, _, at in late}) > 20, "it stands before the wall"


def test_a_wolf_leaves_walled_in_prey_for_the_open_one_and_kills_it():
    run = _run(_world(second=True), until=lambda s: not s.entities[OPEN].combat.alive)

    assert any(quarry == WALLED for quarry, _, _ in run.trace), "setup: the wolf set out for the nearer, walled prey"
    assert run.first_tick is not None, run.trace


def test_control_with_one_opening_the_wolf_kills_the_walled_prey():
    run = _run(_world(opening=True), until=lambda s: not s.entities[WALLED].combat.alive)

    assert run.first_tick is not None, run.trace
    assert ProjectEnd.QUARRY_UNREACHABLE not in _ends(run.final_state)


def test_prey_that_moved_more_than_a_tile_from_where_it_was_given_up_is_hunted_again():
    left = _run(_world(), until=lambda s: ProjectEnd.QUARRY_UNREACHABLE in _ends(s))
    assert left.first_tick is not None, left.trace
    state = left.final_state
    prey = state.entities[WALLED]
    at = state.entities[HUNTER].navigation.position
    moved = replace(prey, navigation=replace(prey.navigation, position=(at[0], at[1] + 6.0)))

    run = _run(replace(state, entities={**state.entities, WALLED: moved}, blocked_tiles=set()), 100, until=lambda s: not s.entities[WALLED].combat.alive)

    assert run.first_tick is not None, run.trace


def test_given_up_prey_is_no_other_food_way_for_a_starving_body():
    """A starving body may try a given-up place again once no other food way is open: prey it gave up on is no such way."""
    left = _run(_world(), until=lambda s: ProjectEnd.QUARRY_UNREACHABLE in _ends(s) and bool(s.entities[HUNTER].cognition.memory.navigation.records))
    assert left.first_tick is not None, left.trace
    state = left.final_state
    hunter = state.entities[HUNTER]
    starving = replace(hunter, biological=replace(hunter.biological, hunger=STARVING_LINE + 1.0))
    x, y = hunter.navigation.position
    with_open_prey = replace(state, entities={**state.entities, OPEN: _game(OPEN, (x, y + 4.0))})

    assert hunger_ranked_body(starving, state) is starving, "with only given-up prey there is no other way, so the given-up place may be tried again"
    assert hunger_ranked_body(starving, with_open_prey) is not starving, "control: open prey is another way, so the given-up place ranks after it"
