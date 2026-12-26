"""A body walks to a guild hall only when it remembers it, through the real kernel
(TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS).

World: one compiled ``hero`` body of ``crowded_frontier`` (seed 42), alone, by day, needs zeroed and inventory empty; the body's known places are cut to what each case tells it.
Setup only; nothing is forced per tick.
"""
from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace, RefusalPurpose
from src.core.enums import Faction
from src.core.state import guild_memberships_of
from src.core.strategic import GoalKind, ProjectEnd
from src.engine.known_places import building_sign, forget, with_known_places
from src.engine.serves import held_against
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import compile_world, empty_inventories, run_scenario

WORLD_ID = "crowded_frontier"
SEED = 42
HALL_KIND = "guild_hall"
MAX_TICKS = 100


def _setup(knows: str):
    """(state, body id, hall id). ``knows``: "hall" remembers it as it stands; "none" remembers no hall; "hostile" remembers it held by a hostile faction;
    "taken" remembers it as it stands and the hall's region has since been taken by a hostile faction."""
    state = compile_world(WORLD_ID, SEED)
    body_id = min(i for i, e in state.entities.items() if e.identity.occupation == "hero" and e.combat.alive and e.navigation.lodged_in is None)
    hall = next(b for b in state.buildings.values() if b.kind == HALL_KIND)
    body = state.entities[body_id]
    body = replace(body, biological=replace(body.biological, hunger=0.0, sleep_debt=0.0, rest_pressure=0.0))
    spatial = body.cognition.memory.spatial
    spatial = forget(spatial, [p for p, place in spatial.known_places.items() if place.place_kind == HALL_KIND])
    body = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, spatial=spatial)))
    state = empty_inventories(replace(state, entities={body_id: body}))
    state = replace(state, world_time=DAY_WORLD_TIME, feature_flags={**(state.feature_flags or {}), "ENABLE_GUILD_QUEST_GENERATION": "OFF"})
    if knows != "none":
        settings = perception_settings()
        sign = building_sign(state, hall, settings)
        if knows == "hostile":
            sign = replace(sign, holder=Faction.MONSTER_HORDE.name.lower())
        place = KnownPlace(f"building:{hall.id}", hall.kind, hall.position, int(state.tick), sign)
        state = replace(state, entities={body_id: with_known_places(state.entities[body_id], [place], settings.known_places_per_kind)})
    if knows == "taken":
        # Influence goes with the owner: land left at its old influence is given back by the ownership law in one tick.
        state = replace(state, regions={rid: replace(r, owner_faction_id=int(Faction.MONSTER_HORDE), influence=-100.0) for rid, r in state.regions.items()})
        assert held_against(state, state.entities[body_id], hall.position)
    return state, body_id, hall.id


def _read(body_id: int, hall_id: int):
    def read(state):
        projects = [p for p in state.entities[body_id].strategic.projects.values() if p.kind == GoalKind.GUILD_JOIN]
        place = state.entities[body_id].cognition.memory.spatial.known_places.get(f"building:{hall_id}")
        refused = None if place is None else place.refusal_tick(RefusalPurpose.MEMBERSHIP)
        return (tuple((p.id, p.ended_by, p.ended_tick) for p in projects), bool(guild_memberships_of(state.guilds, body_id)), refused)
    return read


def _run(knows: str, ticks: int = MAX_TICKS):
    state, body_id, hall_id = _setup(knows)
    read = _read(body_id, hall_id)
    return run_scenario(state, ticks=ticks, observe=read, trace=read, seed=SEED).trace


def test_a_hall_taken_over_unseen_is_walked_to_once_and_refuses():
    readings = _run("taken")
    assert not any(member for _projects, member, _refused in readings)
    projects = readings[-1][0]
    assert [ended for _id, ended, _tick in projects] == [ProjectEnd.WAY_CLOSED], projects
    first_refused = next(refused for _projects, _member, refused in readings if refused is not None)
    assert first_refused == projects[0][2], (first_refused, projects)


def test_a_body_that_remembers_the_hall_walks_there_and_joins():
    assert any(member for _projects, member, _refused in _run("hall"))


@pytest.mark.parametrize("knows", ["none", "hostile"])
def test_a_body_that_knows_no_hall_that_would_take_it_sets_out_for_none(knows):
    readings = _run(knows, 40)
    assert not any(projects or member for projects, member, _refused in readings)
