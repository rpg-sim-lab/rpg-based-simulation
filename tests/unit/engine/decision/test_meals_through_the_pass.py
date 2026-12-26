"""The plan's meal rows through the decision pass (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, step 2.3), each for food the
body carries and for a carcass beside it. Every row has a way out, so that flight can be bid: with none, a hostile that cannot be struck leaves only the meal."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.held_intent import HeldAction, SubjectKind
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, CorpseState, ItemStack, RegionState
from src.engine.carcass import RAW_MEAT_ITEM
from src.engine.decision.danger_reading import read_danger
from src.engine.starvation import STARVING_LINE
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_destinations import retreat_destination
from src.engine.tactical_rest import food_at_hand
from tests.helpers.clock import DAY_WORLD_TIME

TICK = 300
ME, FOE, CORPSE = 1, 2, 50
STARVING, UNDER_STARVING = 100.0, STARVING_LINE - 5.0
ADJACENT, THREE_OFF, SIX_OFF = 11.0, 13.0, 16.0
SOURCES = {"carried": ("EAT_CARRIED", SubjectKind.ITEM), "carcass": ("EAT_AT_CORPSE", SubjectKind.CORPSE)}


def _scene(source, *, hunger, foe_x, struck=False, stepped_closer=False):
    """A wounded human at (10, 10) and a hostile at (``foe_x``, 10) on open ground."""
    me = (V2EntityBuilder(ME).kind("human").properties({"species_id": "human"}).location(10.0, 10.0).biological(hunger=hunger)
          .combat(hp=2, max_hp=100, alive=True).inventory(gold=0).build())
    me = replace(me, inventory=replace(me.inventory, items=[ItemStack("wild_berries", 1)] if source == "carried" else []))
    if struck:
        me = replace(me, combat=replace(me.combat, last_hit_tick=TICK - 1, last_attacker_id=FOE, last_hit_damage=1, last_hit_attackers=(FOE,), last_hit_damages=(1,)))
    foe = V2EntityBuilder(FOE).kind("monster").location(foe_x, 10.0).identity(faction=Faction.MONSTER_HORDE).combat(hp=100, max_hp=100, alive=True, readiness=100.0).build()
    if stepped_closer:
        foe = replace(foe, navigation=replace(foe.navigation, last_position=(foe_x + 1.0, 10.0), last_moved_tick=TICK - 1))
    corpses = {CORPSE: CorpseState(id=CORPSE, original_entity_id=99, position=(10.0, 10.0), items=[ItemStack(RAW_MEAT_ITEM, 3)], decay_tick=TICK + 1000)} if source == "carcass" else {}
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=TICK, seed=1, entities={ME: me, FOE: foe}, corpses=corpses,
                               regions={"open": RegionState(id="open", name="Open", bounds=(-50, -50, 50, 50))})
    return state, me, foe


def _staged(source, standing, **kwargs):
    """The scene with its preconditions held: the meal is at hand, the hostile is perceived with ``standing``, and there is a way out from it."""
    state, me, foe = _scene(source, **kwargs)
    at_hand = food_at_hand(state, me)
    assert at_hand is not None and at_hand[0].kind is SOURCES[source][1], "the meal must be at hand"
    threats = read_danger(me, state).threats
    assert [(t.body.id, t.standing.value) for t in threats] == [(FOE, standing)]
    assert retreat_destination(state, me, [foe], purpose_of(me, None, MovementMode.RETREAT)) is not None, "there must be a way out"
    return state, me


def _payload(update):
    return (update.task.payload_set if update.task is not None else None) or {}


def _eats(update, source):
    held = update.task.held_intent_set if update.task is not None else None
    return _payload(update).get("reason") == SOURCES[source][0] and held is not None and held.action is HeldAction.EAT_HERE


def _does_not_eat(update):
    held = update.task.held_intent_set if update.task is not None else None
    return _payload(update).get("action") != "EAT" and (held is None or held.action is not HeldAction.EAT_HERE)


@pytest.mark.parametrize("source", SOURCES)
def test_a_wounded_starving_body_eats_with_an_idle_hostile_three_tiles_off(source):
    state, me = _staged(source, "NEAR", hunger=STARVING, foe_x=THREE_OFF)
    assert _eats(TacticalDecisionSystem.evaluate_entity_intent(state, me), source)


@pytest.mark.parametrize("source", SOURCES)
def test_it_does_not_eat_when_that_hostile_has_stepped_closer(source):
    state, me = _staged(source, "CLOSING", hunger=STARVING, foe_x=THREE_OFF, stepped_closer=True)
    assert read_danger(me, state).threats[0].band_gap <= 0, "the plan's row is a foe it does not out-band"
    assert _does_not_eat(TacticalDecisionSystem.evaluate_entity_intent(state, me))


@pytest.mark.parametrize("source", SOURCES)
def test_a_starving_body_struck_by_a_hitter_in_reach_does_not_eat(source):
    state, me = _staged(source, "ENGAGED", hunger=STARVING, foe_x=ADJACENT, struck=True)
    assert _does_not_eat(TacticalDecisionSystem.evaluate_entity_intent(state, me))


@pytest.mark.parametrize("source", SOURCES)
def test_a_starving_body_eats_once_its_hitter_stands_still_six_tiles_off(source):
    state, me = _staged(source, "NEAR", hunger=STARVING, foe_x=SIX_OFF, struck=True)
    assert _eats(TacticalDecisionSystem.evaluate_entity_intent(state, me), source)


@pytest.mark.parametrize("source", SOURCES)
def test_under_the_starving_line_a_body_struck_in_reach_does_not_eat(source):
    state, me = _staged(source, "ENGAGED", hunger=UNDER_STARVING, foe_x=ADJACENT, struck=True)
    assert _does_not_eat(TacticalDecisionSystem.evaluate_entity_intent(state, me))
