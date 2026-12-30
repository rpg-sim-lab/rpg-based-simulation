"""A hungry member of a camp walks to a thicket its people know and eats; the same body without the camp as its people's does not know it and searches.
(TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH)

The two kinds are a goblin of the goblin camp and an orc of the orc stronghold, each the compiled body at its own start tile: of its side's bodies in the camp, the one that starts farthest
from a thicket, among those with no thicket within the home radius (or the control would know one too). It is alone, at dawn, hungry, with nothing carried, no coin and nobody spawned by a camp.
Its memory of places is emptied and written again by the rule that writes it at compile time. The one difference in the control: the region's CAMP place is taken away before that write, so the
camp is not declared as its people's."""
from __future__ import annotations

from dataclasses import replace
from typing import Callable, Dict, Sequence, Tuple

import pytest

from src.content.perception_settings import perception_settings
from src.content_semantics.faction import get_faction_id_str
from src.core.state import AuthoritativeState, PlaceKind, ResourceNodeState
from src.core.strategic import SEARCH_TARGET_ID, UNEXPLORED_TARGET_ID
from src.engine.known_places import with_starting_knowledge
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import (
    Arm,
    Stage,
    compile_world,
    empty_inventories,
    run_scenario,
    run_with_control,
)
from tests.helpers.staging import at_time, stage, with_needs

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

WORLD, SEED = "frontier_extended", 42
CAMPS = {"goblin": ("goblin_camp", "goblin_warband"), "orc": ("orc_stronghold", "orc_clan")}
HUNGRY = 85.0
WINDOW = 200  # up to 30 steps, the decision cadence of 20 ticks and 8 ticks to gather


Row = Tuple[int, float, Tuple[float, float], bool, Tuple[int, ...]]  # tick, hunger, position, on a search, charges of the camp's thickets


def _thickets(state: AuthoritativeState, region_id: str) -> Dict[int, ResourceNodeState]:
    x_min, y_min, x_max, y_max = state.regions[region_id].bounds
    return {nid: n for nid, n in state.resource_nodes.items()
            if n.kind == "berry_thicket" and x_min <= n.position[0] <= x_max and y_min <= n.position[1] <= y_max}


def _steps(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _subject(state: AuthoritativeState, species: str) -> int:
    region_id, side = CAMPS[species]
    x_min, y_min, x_max, y_max = state.regions[region_id].bounds
    thickets = _thickets(state, region_id).values()
    reach = perception_settings().home_food_radius_tiles
    found = []
    for body_id, body in sorted(state.entities.items()):
        x, y = body.navigation.position
        if not (body.lifecycle.active and body.combat.alive and get_faction_id_str(body) == side and x_min <= x <= x_max and y_min <= y <= y_max):
            continue
        home = body.navigation.home_position or body.navigation.position
        if any(max(abs(n.position[0] - home[0]), abs(n.position[1] - home[1])) <= reach for n in thickets):
            continue
        found.append((min(_steps((x, y), n.position) for n in thickets), -body_id))
    assert found, f"no {species} of the camp starts beyond the home radius of every thicket"
    return -max(found)[1]


def _alone(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        body = replace(body, inventory=replace(body.inventory, gold=0))
        return replace(state, entities={body_id: body}, camps={})

    return apply


def _without_the_camp_place(region_id: str) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        region = state.regions[region_id]
        camp_places = {pid for pid in region.places if state.places[pid].kind == PlaceKind.CAMP}
        assert camp_places, "the region holds a camp place to take away"
        kept = type(region.places)(pid for pid in region.places if pid not in camp_places)
        return replace(state, regions={**state.regions, region_id: replace(region, places=kept)},
                       places={pid: p for pid, p in state.places.items() if pid not in camp_places})

    return apply


def _remembering_again(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        memory = body.cognition.memory
        memory = replace(memory, spatial=replace(memory.spatial, known_places={}))
        body = replace(body, cognition=replace(body.cognition, memory=memory))
        return with_starting_knowledge(replace(state, entities={**state.entities, body_id: body}), [body_id])

    return apply


def _staged(body_id: int, *first: Stage) -> Stage:
    return stage(*first, _alone(body_id), empty_inventories, at_time(DAWN_WORLD_TIME), with_needs(body_id, hunger=HUNGRY, sleep_debt=0.0),
                 _remembering_again(body_id))


def _row(body_id: int, node_ids: Sequence[int]) -> Callable[[AuthoritativeState], Row]:
    def read(state: AuthoritativeState) -> Row:
        body = state.entities[body_id]
        project = body.strategic.projects.get(body.strategic.current_project_id or "")
        objective = next((o for o in project.objectives if o.id == project.active_objective_id), None) if project else None
        searching = objective is not None and objective.target in (SEARCH_TARGET_ID, UNEXPLORED_TARGET_ID)
        charges = tuple(state.resource_nodes[nid].remaining_charges for nid in node_ids)
        return state.tick, body.biological.hunger, body.navigation.position, searching, charges

    return read


@pytest.mark.parametrize("species", sorted(CAMPS))
def test_a_hungry_camp_member_walks_to_its_peoples_thicket_and_eats_and_without_the_camp_searches(species: str) -> None:
    """The treatment gathers at a thicket it knew at the start and eats; the control has searched and is unfed at that tick."""
    region_id = CAMPS[species][0]
    world = compile_world(WORLD, SEED)
    body_id = _subject(world, species)
    node_ids = tuple(sorted(_thickets(world, region_id)))
    read = _row(body_id, node_ids)

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        body = state.entities[body_id]
        assert list(state.entities) == [body_id] and body.combat.alive and not state.camps, "alone and alive"
        assert body.biological.hunger == HUNGRY, "hungry"
        assert body.inventory.gold == 0 and not body.inventory.items, "no coin and nothing carried"
        assert all(_steps(body.navigation.position, state.resource_nodes[nid].position) > DEFAULT_RADIUS for nid in node_ids), "no thicket in sight"
        known = body.cognition.memory.spatial.known_places
        if arm == "treatment":
            assert {f"node:{nid}" for nid in node_ids} <= set(known), f"it knows its camp's thickets: {sorted(known)}"
        else:
            assert not any(place.seen_state.food_visible for place in known.values()), f"it knows no food place: {sorted(known)}"
        return True

    run = run_with_control(lambda: compile_world(WORLD, SEED), ticks=WINDOW, seed=SEED, observe=read, trace=read, check_setup=check_setup,
                           stage_treatment=_staged(body_id), stage_control=_staged(body_id, _without_the_camp_place(region_id)))

    trace = run.treatment.trace
    meal = next((i for i, row in enumerate(trace) if row[1] < HUNGRY), None)
    assert meal is not None, f"it never ate: {trace[-1]}"
    start = read(run.treatment.initial_state)[4]
    gathered = next((i for i, row in enumerate(trace[:meal + 1]) if any(now < then for now, then in zip(row[4], start))), None)
    assert gathered is not None, f"a thicket it knew at the start has fewer charges: {start} {trace[meal]}"
    thicket = next(nid for nid, now, then in zip(node_ids, trace[gathered][4], start) if now < then)
    assert _steps(trace[gathered][2], world.resource_nodes[thicket].position) <= 1, f"its walk ended at that thicket: {trace[gathered]}"

    control = run.control.trace
    assert any(row[3] for row in control[:meal + 1]), f"the control searches for food before the treatment eats: {control[meal]}"
    assert all(row[1] >= HUNGRY for row in control[:meal + 1]), "the control has not eaten by then"
    later = next((row for row in control if row[1] < HUNGRY), None)
    print(f"{species}: treatment ate at tick {trace[meal][0]}; control ate at {later[0] if later else 'no tick of the window'}")

    again = run_scenario(run.treatment.initial_state, ticks=meal + 1, seed=SEED, observe=read, trace=read)
    assert again.trace == trace[:meal + 1], "the same seed eats at the same tick"
