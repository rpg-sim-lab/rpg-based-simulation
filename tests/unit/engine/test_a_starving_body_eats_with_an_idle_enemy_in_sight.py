"""TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT (owner #1093 7651230714).

At or past the starving line, eating carried food and eating at a corpse give way only to a hostile that ACTS on the body (`need_yields`), not to any present-threat
term. A wounded body has the WOUNDED term against every hostile in view, so before this it starved beside its own food in front of an idle enemy. Below the line the
full terms stand.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, CorpseState, ItemStack
from src.engine.starvation import STARVING_LINE
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_rest import eat_at_corpse_in_place_update, eat_carried_update, in_danger
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.judgement import clock

TICK = 300
JUST_UNDER_THE_LINE = STARVING_LINE - 0.01


def _body(hunger, berries):
    body = (V2EntityBuilder(1).kind("human").properties({"species_id": "human"}).location(10.0, 10.0).biological(hunger=hunger)
            .combat(hp=2, max_hp=100, alive=True).inventory(gold=0).build())
    return replace(body, inventory=replace(body.inventory, items=[ItemStack("wild_berries", 1)] if berries else []))


def _hostile(at=(22.0, 10.0), stepped_from=None):
    """An idle hostile, or with ``stepped_from`` one whose last step (this tick) closed the distance."""
    hostile = (V2EntityBuilder(2).kind("monster").location(*at).identity(faction=Faction.MONSTER_HORDE)
               .combat(hp=100, max_hp=100, alive=True, readiness=100.0).build())
    if stepped_from is not None:
        hostile = replace(hostile, navigation=replace(hostile.navigation, last_position=stepped_from, last_moved_tick=TICK))
    return hostile


def _carried(hunger, hostile):
    return eat_carried_update(_body(hunger, berries=True), [hostile], clock(tick=TICK))


def _at_corpse(hunger, hostile):
    body = _body(hunger, berries=False)
    corpse = CorpseState(id=1000003, original_entity_id=3, position=(10.0, 11.0), items=[ItemStack("wild_berries", 1)], decay_tick=1000)
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=TICK, seed=1, entities={1: body, 2: hostile}, corpses={corpse.id: corpse})
    return eat_at_corpse_in_place_update(state, body, [hostile])


PATHS = pytest.mark.parametrize("meal", [_carried, _at_corpse], ids=["carried", "at_a_corpse"])


def test_the_idle_hostile_is_a_present_threat_to_the_wounded_body():
    """The staging: without this the rows below would pass for the wrong reason."""
    assert in_danger(_body(STARVING_LINE, berries=True), [_hostile()], clock(tick=TICK))


@PATHS
@pytest.mark.parametrize("hunger", [STARVING_LINE, 100.0])
def test_a_wounded_body_past_the_line_eats_with_an_idle_hostile_in_view(meal, hunger):
    update = meal(hunger, _hostile())
    assert update is not None and update.task.payload_set["action"] == "EAT"


@PATHS
def test_a_near_idle_hostile_does_not_stop_the_meal_either(meal):
    """3 tiles away and not stepping: it is the closing step, not the distance, that makes a hostile act."""
    update = meal(100.0, _hostile(at=(13.0, 10.0)))
    assert update is not None and update.task.payload_set["action"] == "EAT"


def test_the_tactical_decision_eats_with_an_idle_hostile_in_view():
    """Through `evaluate_entity_intent`, for a body with no need or drive profile (no safety pressure): nothing ahead of the in-place step takes the tick."""
    body, hostile = _body(100.0, berries=True), _hostile(at=(15.0, 10.0))
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=TICK, seed=1, entities={1: body, 2: hostile})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, body)
    assert update.task is not None and update.task.payload_set["reason"] == "EAT_CARRIED"


@PATHS
def test_the_same_body_below_the_line_does_not_eat(meal):
    assert meal(JUST_UNDER_THE_LINE, _hostile()) is None


@PATHS
def test_a_hostile_acting_on_the_starving_body_stops_the_meal(meal):
    assert meal(100.0, _hostile(at=(13.0, 10.0), stepped_from=(14.0, 10.0))) is None
