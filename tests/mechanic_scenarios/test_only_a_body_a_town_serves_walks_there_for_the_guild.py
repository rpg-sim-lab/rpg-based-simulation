"""A body walks to a town only when the town serves it: the guild visit and the return to town (real kernel, default flags).

A town hall stands in a region a faction holds. A human, whose side holds it, takes the visit. A wolf keeps no coin and a goblin's side is hostile
to the holder: neither takes the visit or a return to town. The goblin's control is the same scene with a town its own side holds (a region nobody
holds has no treasury to pay a quest, so it gives no reason to walk to its hall).
"""
from __future__ import annotations

from src.core.enums import Faction
from src.core.state import BuildingState, RegionState
from src.core.strategic import GoalKind
from src.core.treasury import treasury_key
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

SEED = 42
TICKS = 30
BODY = 1
TOWN = (10.0, 10.0)
NEAR_HALL, FAR_HALL = 100, 101
TOWN_GOALS = {GoalKind.GUILD, GoalKind.TOWN_RETURN}


def _region(rid, west, east, holder):
    return RegionState(id=rid, name=rid, kind="town", bounds=(west, 0, east, 20), owner_faction_id=holder)


def _hall(hall_id, pos):
    return BuildingState(id=hall_id, kind="town_hall", position=pos, hp=500, max_hp=500, functional=True)


def _town_goals(body, regions, halls, town=TOWN):
    """Every town goal the body holds on any tick, with the place its first objective names."""
    rich = {treasury_key(f): 100.0 for f in Faction}  # every holder can pay a quest: these scenes are about whom a town serves
    state = make_state(entities=[body], seed=SEED, buildings=halls, regions={r.id: r for r in regions}, town_center=town, global_resources=rich)

    def read(now):
        return [(p.kind, tuple(p.objectives[0].target_position or ())) for p in now.entities[BODY].strategic.projects.values() if p.kind in TOWN_GOALS]

    run = run_scenario(state, ticks=TICKS, seed=SEED, flags={"no_frame_pacing": True, "no_replay": True}, trace=read, observe=lambda last: None)
    return {goal for tick in run.trace for goal in tick}


def _one_town(body, holder):
    return _town_goals(body, [_region("hometown", 0, 20, holder)], [_hall(NEAR_HALL, TOWN)])


def test_a_human_visits_the_hall_of_the_town_its_side_holds():
    goals = _one_town(make_entity(BODY, kind="human", pos=(3.0, 10.0), faction=Faction.TOWN_COUNCIL), Faction.TOWN_COUNCIL)

    assert (GoalKind.GUILD, TOWN) in goals


def test_a_wolf_beside_a_town_takes_no_town_goal():
    assert _one_town(make_entity(BODY, kind="wolf", pos=(3.0, 10.0), faction=Faction.NEUTRAL), Faction.TOWN_COUNCIL) == set()


def test_a_goblin_takes_no_town_goal_where_the_town_is_held_against_it():
    goblin = make_entity(BODY, kind="goblin", pos=(3.0, 10.0), faction=Faction.MONSTER_HORDE, properties={"faction_id": "goblin_warband"})

    assert _one_town(goblin, Faction.TOWN_COUNCIL) == set()
    assert (GoalKind.GUILD, TOWN) in _one_town(goblin, Faction.MONSTER_HORDE)  # control: the same scene with its own side holding the town


def test_a_human_passes_a_nearer_hostile_hall_for_a_serving_one():
    human = make_entity(BODY, kind="human", pos=(18.0, 10.0), faction=Faction.TOWN_COUNCIL)
    near, far = (23.0, 10.0), (3.0, 10.0)
    regions = [_region("hometown", 0, 20, Faction.TOWN_COUNCIL), _region("war_camp", 21, 40, Faction.MONSTER_HORDE)]

    goals = _town_goals(human, regions, [_hall(NEAR_HALL, near), _hall(FAR_HALL, far)], town=far)

    assert (GoalKind.GUILD, far) in goals
    assert (GoalKind.GUILD, near) not in goals
