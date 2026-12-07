"""The SEARCH step (M1 item 4 S2a, rpg-designer Q5; TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES): a subject that knows no way to meet its need, with every earlier step closed, walks a deterministic search leg:
homed and outside its range it heads home, else it sweeps one cardinal direction clamped into its range or region. No random number; a threat outranks it; with no region there is no step."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.base import NeedAccess, OpeningStepKind
from src.ai.goals.opening_steps import first_open_step, opening_steps
from src.ai.goals.scorers import EatScorer
from src.content.perception_settings import perception_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import AuthoritativeState, RegionState, ResourceNodeState
from src.engine.known_places import with_known_places
from src.engine.need_pull import HUNGER_LINE


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


LEG = perception_settings().search_leg_tiles
LEG_TICKS = perception_settings().search_leg_ticks


def _wolf(pos=(50.0, 50.0), home=None, leash=0.0, hunger=0.75 * HUNGER_LINE, eid=1):
    nav = {"home_position": home, "leash_radius": leash} if home is not None else {}
    e = V2EntityBuilder(eid).kind("wolf").location(*pos).navigation(**nav).build()
    return replace(e, biological=replace(e.biological, hunger=hunger))


def _state(*entities, tick=500, region=True, nodes=()):
    regions = {"r": RegionState(id="r", name="r", bounds=(0, 0, 100, 100), kind="WILDERNESS")} if region else {}
    return AuthoritativeState(tick=tick, seed=1, world_time=1000, entities={e.id: e for e in entities}, regions=regions, resource_nodes={n.id: n for n in nodes})


def _search(entity, state):
    return next(s for s in opening_steps(entity, state) if s.kind is OpeningStepKind.SEARCH)


def test_search_is_the_last_step_and_a_body_that_knows_no_way_sweeps_a_cardinal_leg_inside_its_region():
    wolf = _wolf()
    state = _state(wolf)
    assert opening_steps(wolf, state)[-1].kind is OpeningStepKind.SEARCH
    step = _search(wolf, state)
    d = (wolf.id + state.tick // LEG_TICKS) % 4
    expected = [(50.0, 50.0 - LEG), (50.0 + LEG, 50.0), (50.0, 50.0 + LEG), (50.0 - LEG, 50.0)][d]
    assert step.available and step.target_pos == expected


def test_the_leg_turns_by_leg_ticks_and_is_the_same_for_the_same_inputs():
    wolf = _wolf()
    a, b, again = _search(wolf, _state(wolf, tick=500)), _search(wolf, _state(wolf, tick=500 + LEG_TICKS)), _search(wolf, _state(wolf, tick=500))
    assert a.target_pos == again.target_pos and a.target_pos != b.target_pos


def test_outside_its_range_a_homed_body_heads_home():
    wolf = _wolf(pos=(80.0, 50.0), home=(50.0, 50.0), leash=8.0)
    step = _search(wolf, _state(wolf))
    assert step.available and step.target_pos == (50.0, 50.0)


def test_inside_its_range_the_sweep_point_is_clamped_into_the_range():
    wolf = _wolf(pos=(50.0, 50.0), home=(50.0, 50.0), leash=4.0)
    for tick in range(500, 500 + 4 * LEG_TICKS, LEG_TICKS):
        step = _search(wolf, _state(wolf, tick=tick))
        assert step.available and abs(step.target_pos[0] - 50.0) + abs(step.target_pos[1] - 50.0) <= 4.0 + 1e-9


def test_a_food_place_it_knows_wins_over_the_search_and_a_threat_outranks_the_pull(monkeypatch):
    import src.ai.goals.scorers as scorers
    berries = ResourceNodeState(id=10, kind="berry_thicket", position=(53.0, 50.0), yields_item="wild_berries", remaining_charges=4, max_charges=8, required_ticks=8)
    herb = V2EntityBuilder(2).kind("human").location(50.0, 50.0).build()   # a coin-keeping body that forages
    herb = replace(herb, biological=replace(herb.biological, hunger=0.75 * HUNGER_LINE))
    herb = with_known_places(herb, [KnownPlace("node:10", "berry_thicket", (53.0, 50.0), 500, PlaceSign(open=True, food_visible=True))], 8)
    state = _state(herb, nodes=[berries])
    assert first_open_step(herb, state).kind is OpeningStepKind.FORAGE   # an earlier step wins: the search ends when a food place is known
    wolf = _wolf()
    state_w = _state(wolf)
    monkeypatch.setattr(scorers, "acting_threat_to", lambda entity, state: True)
    score = EatScorer().score(wolf, state_w)
    assert score.opening_step is OpeningStepKind.SEARCH and score.utility == pytest.approx(wolf.biological.hunger)   # a present threat outranks it


def test_the_search_ticks_carry_no_known_way_and_a_body_with_no_region_has_no_step():
    wolf = _wolf()
    score = EatScorer().score(wolf, _state(wolf))
    assert score.opening_step is OpeningStepKind.SEARCH and score.need_access is NeedAccess.NO_KNOWN_WAY and not score.no_open_step
    nowhere = EatScorer().score(wolf, _state(wolf, region=False))
    assert nowhere.opening_step is None and nowhere.no_open_step and nowhere.need_access is NeedAccess.NO_WAY_WITHIN_REACH
