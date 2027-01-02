"""TCK-20261007-A-NEED-WITH-NO-OPEN-WAY-PULLS-TOWARD-THE-STEP-THAT-OPENS-ONE-SURV-07-AMENDMENT (decision 27):
when no way to eat is open, the hungry subject's pull goes to the step that opens one, and a subject with no step stays honestly hungry."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.base import NeedAccess, OpeningStepKind
from src.engine.need_pull import HUNGER_LINE
from src.ai.goals.opening_steps import _can_help_now, first_open_step, opening_steps
from src.ai.goals.scorers import EatScorer
from src.core.builder import V2EntityBuilder
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace
from src.core.state import AuthoritativeState, BuildingState, ItemStack, ResourceNodeState
from src.engine.known_places import building_sign, node_sign, with_known_places

BLOCKER_CEILING = 103.8


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    from src.content.repository import CatalogRepository
    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers

    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _hero(gold=0, hunger=0.75 * HUNGER_LINE, items=()):
    hero = V2EntityBuilder(1).kind("human").location(0.0, 0.0).build()  # a coin-keeping kind: D43, 2.224 (a funded hero must be admitted to the inn meal)
    hero = replace(hero, biological=replace(hero.biological, hunger=hunger))
    return replace(hero, inventory=replace(hero.inventory, gold=gold, items=list(items)))


def _node(node_id, pos, item="wild_berries", charges=4, cooldown=0):
    return ResourceNodeState(
        id=node_id, kind="berry_thicket", position=pos, yields_item=item, remaining_charges=charges, max_charges=8,
        required_ticks=8, cooldown_remaining=cooldown)


def _state(nodes=(), inn=(5.0, 0.0)):
    buildings = {20003: BuildingState(id=20003, kind="inn", position=inn, functional=True)} if inn else {}
    return AuthoritativeState(tick=500, seed=1, world_time=1000, buildings=buildings, resource_nodes={n.id: n for n in nodes})

# 2026-12-07, owner yes #1045 7487080622 (S2a fixture batch): the readers choose among the places the body KNOWS, so each scene seeds what the body could have perceived: the nodes here are 3 to 9 tiles from a hero at (0, 0),
# the inn 5 tiles away, all inside the perception radius (10); the sign is what node_sign / building_sign produce. Nothing else about a scene or an assertion changes.
def _knowing(entity, state, inn=False):
    settings = perception_settings()
    places = [KnownPlace(f"node:{n.id}", n.kind, n.position, int(state.tick), node_sign(n, settings)) for n in state.resource_nodes.values()]
    if inn:
        places += [KnownPlace(f"building:{b.id}", b.kind, b.position, int(state.tick), building_sign(state, b, settings)) for b in state.buildings.values()]
    return with_known_places(entity, places, 8)



@pytest.mark.parametrize("items", [(), (ItemStack("iron_ore", 3),)], ids=["no_goods", "goods"])
@pytest.mark.parametrize("building", ["shop", "town_hall"])
def test_a_body_that_can_pay_takes_a_look_through_any_place_it_knows(building, items):
    """Designer rule 2027-01-02: a body that can pay takes one look at a town it knows through any place there, with or without goods to sell."""
    known = BuildingState(id=20004, kind=building, position=(3.0, 0.0), functional=True)
    state = AuthoritativeState(tick=500, seed=1, world_time=1000, buildings={known.id: known})
    place = KnownPlace(f"building:{known.id}", known.kind, known.position, 500, building_sign(state, known, perception_settings()))
    assert _can_help_now(state, _hero(gold=284, items=items), place)


def test_the_corpus_food_item_is_declared_edible_and_herb_is_not():
    from src.core.items import food_hunger_recovery
    assert food_hunger_recovery("wild_berries") > 0.0
    assert food_hunger_recovery("herb") == 0.0 and food_hunger_recovery("healing_flower") == 0.0


def test_forage_picks_the_nearest_food_node_with_charges():
    near, far = _node(10, (3.0, 0.0)), _node(11, (9.0, 0.0))
    state = _state([far, near])
    step = first_open_step(_knowing(_hero(), state), state)
    assert step.kind is OpeningStepKind.FORAGE and step.target_id == "10" and step.target_pos == (3.0, 0.0)


@pytest.mark.parametrize("node", [
    _node(10, (3.0, 0.0), charges=0), _node(10, (3.0, 0.0), cooldown=5), _node(10, (3.0, 0.0), item="herb"),
], ids=["depleted", "on_cooldown", "yields_inedible_item"])
def test_forage_is_not_open_without_a_usable_food_node(node):
    state = _state([node])
    forage = opening_steps(_knowing(_hero(), state), state)[0]
    assert forage.kind is OpeningStepKind.FORAGE and not forage.available and forage.reason


def test_forage_is_not_open_without_room_to_carry():
    hero = _hero()
    full = replace(hero, inventory=replace(hero.inventory, max_slots=1, items=[ItemStack("wood", 1)]))
    state = _state([_node(10, (3.0, 0.0))])
    forage = opening_steps(_knowing(full, state), state)[0]
    assert not forage.available and "room" in forage.reason


def test_the_steps_without_content_report_unavailable_with_a_reason():
    steps = {s.kind: s for s in opening_steps(_hero(), _state([_node(10, (3.0, 0.0))]))}
    for kind in (OpeningStepKind.EARN_THEN_BUY, OpeningStepKind.ASK):
        assert not steps[kind].available and steps[kind].reason


def test_a_subject_with_no_inn_within_reach_is_pulled_to_the_food_node_above_the_ordinary_ceiling():
    state = _state([_node(10, (3.0, 0.0))], inn=None)
    score = EatScorer().score(_knowing(_hero(gold=0), state), state)
    assert score.need_access is NeedAccess.NO_WAY_WITHIN_REACH and score.opening_step is OpeningStepKind.FORAGE
    assert score.target_id == "10" and score.target_pos == (3.0, 0.0) and not score.no_open_step
    assert score.utility > BLOCKER_CEILING


def test_a_subject_with_no_inn_and_a_food_node_forages_too():
    state = _state([_node(10, (3.0, 0.0))], inn=None)
    score = EatScorer().score(_knowing(_hero(gold=50), state), state)
    assert score.need_access is NeedAccess.NO_WAY_WITHIN_REACH and score.opening_step is OpeningStepKind.FORAGE


def test_a_subject_that_can_pay_goes_to_the_inn_not_the_node_and_one_that_cannot_takes_the_opening_step():  # [TAG C REMOVED LAW] was: ..._whatever_it_holds (free meals stand)
    """Decision 73: an inn in reach is a way only for a subject that holds the price; without it the pull goes to the step that opens a way (forage)."""
    state = _state([_node(10, (3.0, 0.0))])
    paying = EatScorer().score(_knowing(_hero(gold=5), state, inn=True), state)
    assert paying.need_access is NeedAccess.WAY_WITHIN_REACH and paying.target_pos == (5.0, 0.0) and paying.opening_step is None
    broke = EatScorer().score(_knowing(_hero(gold=0), state, inn=True), state)
    assert broke.need_access is NeedAccess.NO_WAY_WITHIN_REACH and broke.opening_step is OpeningStepKind.FORAGE


def test_no_step_the_subject_can_take_is_a_typed_state_and_keeps_the_raw_hunger():
    hunger = 0.75 * HUNGER_LINE
    state = _state([_node(10, (3.0, 0.0), charges=0)], inn=None)
    score = EatScorer().score(_knowing(_hero(gold=0, hunger=hunger), state), state)
    assert score.no_open_step and score.opening_step is None and score.target_id is None
    assert score.need_access is NeedAccess.NO_WAY_WITHIN_REACH and score.utility == pytest.approx(hunger)


def test_a_present_threat_outranks_the_pull_to_the_node(monkeypatch):
    import src.ai.goals.scorers as scorers
    monkeypatch.setattr(scorers, "acting_threat_to", lambda entity, state: True)
    hunger = 0.75 * HUNGER_LINE
    state = _state([_node(10, (3.0, 0.0))], inn=None)
    score = EatScorer().score(_knowing(_hero(gold=0, hunger=hunger), state), state)
    assert score.opening_step is OpeningStepKind.FORAGE and score.utility == pytest.approx(hunger)
