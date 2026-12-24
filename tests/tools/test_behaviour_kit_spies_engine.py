"""The hunger and predation spies built from the real ``src``: a changed engine signature or bar fails here, not in a kit run."""
from __future__ import annotations

import pytest

from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.engine import behavior_consumers
from src.engine.appraisal import Relation
from tests.helpers.judgement import clock
from tools.rpg_measure.behaviour_probes import spies as spy_lib

HUNGER = spy_lib._module("hunger", spy_lib.HERE / "hunger.py", "_test_engine_spy_")
PREDATION = spy_lib._module("predation", spy_lib.HERE / "predation.py", "_test_engine_spy_")


@pytest.fixture(autouse=True)
def _catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    behavior_consumers.configure_behavior_consumers(repo)
    yield
    behavior_consumers.reset_behavior_consumers()


def _body(eid: int, species: str, faction: Faction, x: float):
    return (V2EntityBuilder(eid).kind(species).location(10.0, x)
            .identity(role=EntityRole.MONSTER, faction=faction, properties={"species_id": species})
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True)
            .lifecycle(active=True).biological(hunger=99.0).build())


def test_the_predation_spy_classifies_a_real_pair():
    wolf, human = _body(1, "wolf", Faction.NEUTRAL, 10.0), _body(2, "human", Faction.TOWN_COUNCIL, 11.0)
    state = clock(tick=5, entities={1: wolf, 2: human})
    kills = PREDATION.engine_kills()
    name, feeding = kills.classify(state, wolf, human)
    assert name in Relation.__members__ and feeding is (name == "PREDATION")
    assert (kills.species_of(wolf), kills.species_of(human)) == ("wolf", "human")


def test_the_hunger_observer_accepts_the_engines_bars():
    observer = HUNGER.engine_observer(HUNGER.load_bars())
    wolf = _body(1, "wolf", Faction.NEUTRAL, 10.0)
    assert observer.species(wolf) == "wolf" and observer.rates["wolf"]
