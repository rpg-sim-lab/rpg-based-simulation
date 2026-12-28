"""Kernel scenario (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA): a wolf struck by a lizardfolk beside it flees when
there is a way out and strikes back when there is none. The two rows differ only in the region, which is what gives a flight a destination.

The person's case of the same scene is in `test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel.py` (a compiled council worker).

The blow is staged as the two typed records a landed hit writes: the hit record and the open fight's damage taken. The second is needed because a
lizardfolk can eat a wolf, and such a body is struck back only once it has taken hp from the subject in the open fight.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.fight import FightOpponent, FightRecord
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, RegionState
from src.engine.tactical_destinations import retreat_destination
from tests.helpers.clock import DAY_WORLD_TIME
from tests.mechanic_scenarios.test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel import (
    FIGHT_START,
    FIGHT_TICKS,
    LIZARDFOLK_ID,
    _body,
    _kernel,
    _struck,
)

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

WOLF_ID = 9003
BLOW_TICK = FIGHT_START - 1


def _struck_wolf():
    wolf = _struck(_body(WOLF_ID, "wolf", "wild_beast_pack", (30.0, 30.0)), LIZARDFOLK_ID, BLOW_TICK)
    record = FightRecord((FightOpponent(LIZARDFOLK_ID, 1, None, taken=wolf.combat.last_hit_damage),), started_tick=BLOW_TICK, last_blow_tick=BLOW_TICK,
                         own_level=1, own_band=None)
    return replace(wolf, combat=replace(wolf.combat, fight_record=record))


@pytest.mark.parametrize("way_out, struck_back_and_fled", [(True, (False, True)), (False, (True, False))], ids=["a_way_out", "cornered"])
def test_a_struck_wolf_flees_with_a_way_out_and_strikes_back_without_one(way_out, struck_back_and_fled):
    wolf = _struck_wolf()
    lizardfolk = _body(LIZARDFOLK_ID, "lizardfolk", "swamp_tribe", (31.0, 30.0))
    land = RegionState(id="land", name="Land", bounds=(0, 0, 80, 80))
    state = AuthoritativeState(tick=FIGHT_START, seed=1, entities={WOLF_ID: wolf, LIZARDFOLK_ID: lizardfolk}, world_time=DAY_WORLD_TIME,
                               regions={land.id: land} if way_out else {})
    destination = retreat_destination(state, wolf, [lizardfolk], purpose_of(wolf, None, MovementMode.RETREAT))
    assert (destination is not None) is way_out, f"the scene must differ in the way out: {destination}"

    kernel = _kernel(state)
    fled = False
    try:
        for _ in range(FIGHT_TICKS):
            kernel.tick_once()
            fled = fled or kernel.state.entities[WOLF_ID].navigation.movement_mode == MovementMode.RETREAT
        struck_back = kernel.state.entities[LIZARDFOLK_ID].combat.last_attacker_id == WOLF_ID
    finally:
        kernel.shutdown()
    assert (struck_back, fled) == struck_back_and_fled
