"""TOWN_RETURN is scored only for a body the town has a use for: one that keeps coin, where the town is not held against it. Where its home lies says nothing."""
from __future__ import annotations

from dataclasses import replace

import pytest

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


def _no_coin(kind="wolf"):
    return make_entity(1, kind=kind, pos=(40.0, 10.0), faction=Faction.NEUTRAL)


def test_a_body_that_keeps_coin_is_scored():
    assert _score(_coin_keeper()) > 0.0


@pytest.mark.parametrize("kind", ["wolf", "small_plant_eater"])
def test_a_wild_body_placed_on_town_ground_is_not_scored(kind):
    assert _score(_no_coin(kind), home=TOWN) == 0.0


def test_a_resident_with_coin_is_scored():
    assert _score(_coin_keeper(), home=TOWN) > 0.0


def test_a_body_with_no_coin_and_no_settlement_home_is_not_scored():
    assert _score(_no_coin()) == 0.0
    assert _score(_no_coin(), home=(40.0, 10.0)) == 0.0


def test_a_town_held_against_the_body_is_not_scored():
    assert _score(_coin_keeper(Faction.MONSTER_HORDE)) == 0.0
