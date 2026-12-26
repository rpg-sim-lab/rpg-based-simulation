"""A range-bound subject judges its ways to eat inside its range (owner decision D57, the designer's range rule).

A subject with a leash above 0 (a leashed animal or monster) only targets a way within its leash radius of home; one with nothing
in range has no open step and stays honestly hungry (SURV-06). A subject with no range-bound home (people) has every way in range.
Staging asserts the verdicts, never a death count.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import NeedAccess, OpeningStepKind
from src.ai.goals.opening_steps import first_open_step
from src.ai.goals.scorers import EatScorer
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, BuildingState, ResourceNodeState
from src.engine.need_pull import HUNGER_LINE
from src.engine.rpg_depth import LeashService

HOME = (50.0, 50.0)
RADIUS = 10.0


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _subject(leash=RADIUS):
    # "goblin" is the species (it keeps coin, D43); "goblin_warrior" is an archetype name, not a species, so it never did (2.224: a funded body must be a coin-keeper to be admitted to the inn)
    e = V2EntityBuilder(1).kind("goblin").location(*HOME).navigation(home_position=HOME, leash_radius=leash).build()
    return replace(e, biological=replace(e.biological, hunger=0.75 * HUNGER_LINE))


def _node(node_id, pos):
    return ResourceNodeState(id=node_id, kind="berry_thicket", position=pos, yields_item="wild_berries", remaining_charges=4,
                             max_charges=8, required_ticks=8, cooldown_remaining=0)

# 2026-12-07, owner yes #1045 7487080622 (S2a fixture batch): the readers choose among the places the body KNOWS, so the body here knows the two berry thickets (10 at (58, 50), 11 at (51, 62)); the second is 12 tiles from HOME, so it was seen while patrolling inside its range (e.g. from (51, 52)), not from home, which it stands 8 tiles from (node 10) (inside the perception radius, in sight);
# the sign is what node_sign produces. Nothing else about the scene or any assertion changes.
def _knowing(entity, state):
    from src.content.perception_settings import perception_settings
    from src.core.cognition import KnownPlace
    from src.engine.known_places import node_sign, with_known_places
    settings = perception_settings()
    return with_known_places(entity, [KnownPlace(f"node:{n.id}", n.kind, n.position, int(state.tick), node_sign(n, settings)) for n in state.resource_nodes.values()], 8)



def _state(inn=None, nodes=()):
    buildings = {20003: BuildingState(id=20003, kind="inn", position=inn, functional=True)} if inn else {}
    return AuthoritativeState(tick=500, seed=1, world_time=1000, buildings=buildings, resource_nodes={n.id: n for n in nodes})


def test_the_range_is_the_manhattan_distance_from_home_within_the_leash_radius():
    e = _subject()
    assert LeashService.way_in_range(e, (55.0, 55.0))       # 10 away: on the line, inside
    assert not LeashService.way_in_range(e, (56.0, 55.0))   # 11 away: outside
    assert LeashService.way_in_range(e, None)


def test_a_subject_with_no_range_bound_home_has_every_way_in_range():
    assert LeashService.way_in_range(_subject(leash=0.0), (500.0, 500.0))


def test_a_range_bound_subject_does_not_target_an_inn_outside_its_range():
    score = EatScorer().score(_subject(), _state(inn=(90.0, 50.0)))
    # 2026-12-08, owner yes #1045 7502872778 (S2a batch 5): the inn outside the range is still not the target; the body knows no way, so it searches inside its range.
    # 2026-12-09, owner yes #1045 7547680688 (S2a T2): the first in-range cell target is (52, 52) under cell side 8 and mark 2 (was (50, 60) under the batch-5 geometry); the inn at (90, 50) is still never the target.
    assert score.opening_step is OpeningStepKind.SEARCH and score.need_access is NeedAccess.NO_KNOWN_WAY and not score.no_open_step and score.target_pos == (52.0, 52.0) and score.target_pos != (90.0, 50.0)


def test_a_person_targets_the_same_inn():
    person = _subject(leash=0.0)
    state = _state(inn=(90.0, 50.0))
    # 2026-12-07, owner yes #1045 7487662155 (S2a fixture batch 3, the inns): the inn is 40 tiles from HOME, so it can only be known as S1's starting knowledge gives a settlement person [H]: the goblin keeps coin and trades
    # (S1's _person_places gate property; the scene builds no region, so the helper itself cannot run): the record is built by S1's own constructor. Nothing else changes.
    from src.content.perception_settings import perception_settings
    from src.engine.known_places import _building_place, with_known_places
    person = with_known_places(person, [_building_place(state, b,int(state.tick), perception_settings()) for b in state.buildings.values()], 8)
    score = EatScorer().score(replace(person, inventory=replace(person.inventory, gold=5)), state)  # [TAG A FUND] holds the price: the test is about range, not payment
    assert score.target_pos == (90.0, 50.0) and not score.no_open_step


def test_a_person_holding_nothing_has_no_inn_to_target_under_atomic():
    """[TAG A, new ATOMIC gold-0 case for class 2] the range is free, the purse is empty: no way to the inn. The subject keeps coin (a goblin), so with no way open the pull goes to the last opening
    step, seek-work at the town centre (D73): the target is NOT the inn and the access is NO_WAY_WITHIN_REACH. Kills the mutant that drops the gold check from the inn's admission (`payment_covers`
    always true): the inn way would open and the target would be the inn at (90, 50)."""
    person = _subject(leash=0.0)
    score = EatScorer().score(replace(person, inventory=replace(person.inventory, gold=0)), _state(inn=(90.0, 50.0)))
    assert score.target_pos != (90.0, 50.0) and score.target_id != "20003"  # the target is not the inn
    assert score.need_access is NeedAccess.NO_WAY_WITHIN_REACH  # and the way is not the inn way


def test_a_range_bound_subject_forages_a_node_inside_its_range_and_not_a_nearer_one_outside():
    inside, outside = _node(10, (58.0, 50.0)), _node(11, (51.0, 62.0))  # 8 away; 13 away
    both, only_outside = _state(nodes=[outside, inside]), _state(nodes=[outside])
    step = first_open_step(_knowing(_subject(), both), both)
    assert step.kind is OpeningStepKind.FORAGE and step.target_id == "10"
    # 2026-12-08, owner yes #1045 7502872778 (S2a batch 5): the node outside the range is still not foraged; the only open step is SEARCH.
    # 2026-12-09, owner yes #1045 7547680688 (S2a T3): the first in-range cell target is (52, 52), as in the inn test above.
    step = first_open_step(_knowing(_subject(), only_outside), only_outside)
    assert step.kind is OpeningStepKind.SEARCH and step.target_pos == (52.0, 52.0)
