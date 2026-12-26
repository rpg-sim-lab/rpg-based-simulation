"""A stranger whose only mark is the "intruder" label, and who only stands there, is no danger: a badly hurt body carries on (ch04, "Whom a body goes to fight").

Real kernel ticks, default flags, two bodies alone on open ground by day; the stranger is staged so that it never gets to act.
MAIN    a hungry hurt lizardfolk 7 (and 3) tiles from a merchant eats the meat it carries; neither it nor a hurt, unhungry wolf 7 tiles from a townsperson ever keeps
        away or flees. Before the change both kept away from the idle stranger.
CONTROL the same pair just after the stranger struck: the observer flees, keeps away or strikes back.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.held_intent import HeldAction
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, RegionState
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

START, TICKS = 117, 25
OBSERVER, STRANGER = 1, 2
REACTIONS = {HeldAction.FLEE, HeldAction.KEEP_AWAY, HeldAction.STRIKE}
# Observer: who it is, hp of 100, attack, hunger. The wolf stays under the hunting line (40), so the townsperson is not its prey.
# The lizardfolk is over the line for eating what it carries, with a hunger pull below the bid of keeping away from a near threat.
WOLF = {"who": ("wolf", "wild_beast_pack"), "hp": 25, "atk": 60, "hunger": 10.0, "food": 0}
TRIBESMAN = {"who": ("lizardfolk", "swamp_tribe"), "hp": 40, "atk": 10, "hunger": 42.0, "food": 2}
SCENES = [pytest.param(WOLF, ("human", "town_council"), id="wolf"), pytest.param(TRIBESMAN, ("human", "merchant_league"), id="lizardfolk")]


def _body(eid, who, x, *, hp=100, atk=10, readiness=100.0):
    species, faction_id = who
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    return (V2EntityBuilder(eid).kind(species).location(x, 20.0).identity(faction=bucket, properties={"species_id": species, "faction_id": faction_id})
            .lifecycle(active=True).inventory(gold=0)
            .combat(hp=hp, max_hp=100, atk=atk, attack_range=1, alive=True, readiness=readiness, readiness_speed=readiness / 10.0).build())


def _run(observer, stranger, *, tiles=7, struck=False):
    """The observer's held actions over the window, and its hunger at the end."""
    me = _body(OBSERVER, observer["who"], 20.0, hp=observer["hp"], atk=observer["atk"])
    me = replace(me, biological=replace(me.biological, hunger=observer["hunger"]))
    if observer["food"]:
        me = replace(me, inventory=replace(me.inventory, items=(ItemStack(item_id="raw_meat", quantity=observer["food"]),)))
    if struck:
        me = replace(me, combat=replace(me.combat, last_attacker_id=STRANGER, last_hit_tick=START - 1, last_hit_damage=8,
                                        last_hit_attackers=(STRANGER,), last_hit_damages=(8,)))
    them = _body(STRANGER, stranger, 20.0 + tiles, readiness=0.0)  # never ready, so it never steps or strikes
    state = AuthoritativeState(tick=START, seed=42, entities={OBSERVER: me, STRANGER: them}, world_time=DAY_WORLD_TIME,
                               regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60))})
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(42), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    held = set()
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            intent = kernel._state.entities[OBSERVER].task.held_intent
            if intent is not None:
                held.add(intent.action)
        return held, kernel._state.entities[OBSERVER].biological.hunger
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("tiles", [7, 3])  # 3 is the control's distance: what draws a reaction there is the blow, not nearness
@pytest.mark.parametrize("observer,stranger", SCENES)
def test_a_hurt_body_carries_on_beside_an_idle_intruder(observer, stranger, tiles):
    held, hunger = _run(observer, stranger, tiles=tiles)
    assert not held & REACTIONS, f"an idle stranger was treated as a danger: {held}"
    if observer["food"]:
        assert hunger < observer["hunger"], f"it did not eat what it carries: hunger {hunger}"


@pytest.mark.parametrize("observer,stranger", SCENES)
def test_control_the_same_body_reacts_once_the_stranger_has_struck(observer, stranger):
    held, _ = _run(observer, stranger, tiles=3, struck=True)
    assert held & REACTIONS, f"a blow drew no reaction: {held}"
