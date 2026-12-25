"""TOWN_RETURN is scored only for a body the town has a use for: one that keeps coin or is homed in a settlement, where the town is not held against it."""
from __future__ import annotations

from dataclasses import replace

from src.ai.goals.scorers import TownScorer
from src.core.enums import Faction
from src.core.state import RegionState
from tests.helpers.entities import make_entity, make_state

TOWN = (10.0, 10.0)


def _score(body, holder=Faction.TOWN_COUNCIL, home=None):
    body = replace(body, navigation=replace(body.navigation, home_position=home), biological=replace(body.biological, hunger=90.0))
    town = RegionState(id="hometown", name="hometown", kind="town", bounds=(0, 0, 20, 20), owner_faction_id=holder)
    wild = RegionState(id="wild", name="wild", kind="forest", bounds=(30, 0, 50, 20))
    state = make_state(entities=[body], regions={"hometown": town, "wild": wild}, town_center=TOWN)
    return TownScorer().score(body, state).utility


def _coin_keeper(faction=Faction.TOWN_COUNCIL):
    return make_entity(1, kind="human", pos=(40.0, 10.0), faction=faction)


def _no_coin():
    return make_entity(1, kind="wolf", pos=(40.0, 10.0), faction=Faction.NEUTRAL)


def test_a_body_that_keeps_coin_is_scored():
    assert _score(_coin_keeper()) > 0.0


def test_a_body_homed_in_a_settlement_is_scored_without_coin():
    assert _score(_no_coin(), home=TOWN) > 0.0


def test_a_body_with_no_coin_and_no_settlement_home_is_not_scored():
    assert _score(_no_coin()) == 0.0
    assert _score(_no_coin(), home=(40.0, 10.0)) == 0.0


def test_a_town_held_against_the_body_is_not_scored():
    assert _score(_coin_keeper(Faction.MONSTER_HORDE)) == 0.0
