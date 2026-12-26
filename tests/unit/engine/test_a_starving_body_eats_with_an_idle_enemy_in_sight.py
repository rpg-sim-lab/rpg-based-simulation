"""TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT (owner #1093 7651230714).

A starving, wounded body eats what it carries with an idle enemy in view. The meal is now weighed by the scored brain (eating here bids the hunger pull
against flight and the strike), so the per-path "yields to an acting hostile" rows of the deleted in-place step are gone.
"""
from __future__ import annotations

from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, ItemStack
from src.engine.starvation import STARVING_LINE
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_rest import in_danger
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.judgement import clock

TICK = 300


def _body(hunger, berries):
    body = (V2EntityBuilder(1).kind("human").properties({"species_id": "human"}).location(10.0, 10.0).biological(hunger=hunger)
            .combat(hp=2, max_hp=100, alive=True).inventory(gold=0).build())
    return replace(body, inventory=replace(body.inventory, items=[ItemStack("wild_berries", 1)] if berries else []))


def _hostile(at=(22.0, 10.0)):
    """An idle hostile."""
    return (V2EntityBuilder(2).kind("monster").location(*at).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=100, max_hp=100, alive=True, readiness=100.0).build())


def test_the_idle_hostile_is_a_present_threat_to_the_wounded_body():
    """The staging: without this the rows below would pass for the wrong reason."""
    assert in_danger(_body(STARVING_LINE, berries=True), [_hostile()], clock(tick=TICK))


def test_the_tactical_decision_eats_with_an_idle_hostile_in_view():
    """Through `evaluate_entity_intent`, for a body with no need or drive profile (no safety pressure): at no danger the meal is taken where it stands."""
    body, hostile = _body(100.0, berries=True), _hostile(at=(15.0, 10.0))
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=TICK, seed=1, entities={1: body, 2: hostile})
    update = TacticalDecisionSystem.evaluate_entity_intent(state, body)
    assert update.task is not None and update.task.payload_set["reason"] == "EAT_CARRIED"
