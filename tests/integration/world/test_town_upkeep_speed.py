"""Debts and upkeep run on the same ticks whatever the profile's town cadence; the heal stays on the town passes."""
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent, OwedRecord, RegionState
from src.core.treasury import treasury_key
from src.core.updates import StateUpdate
from src.engine.apply import ApplyPath
from src.engine.cadence import SystemCadence
from src.engine.pipeline import AuthoritativeApplyPipeline
from src.engine.upkeep_settings import upkeep_period_ticks

HOLDER = Faction.TOWN_COUNCIL
KEY = treasury_key(HOLDER)


def _town() -> AuthoritativeState:
    region = RegionState(id="town", name="Town", bounds=(0, 0, 20, 20), kind="TOWN", owner_faction_id=HOLDER)
    inn = BuildingState(id=1, kind="inn", position=(5, 5), functional=True, inventory=InventoryComponent(gold=0), maintenance_shifts_needed=1, maintenance_shifts_done=1)
    hall = BuildingState(id=2, kind="town_hall", position=(8, 8), functional=True, inventory=InventoryComponent(gold=0), maintenance_shifts_needed=3)
    creditor = V2EntityBuilder(7).kind("peasant").location(2.0, 2.0).combat(alive=True, hp=10).inventory(gold=0).build()
    return AuthoritativeState(tick=1, seed=1, regions={"town": region}, buildings={1: inn, 2: hall}, entities={7: creditor},
                              global_resources={KEY: 20.0}, owed={"a": OwedRecord("a", 7, HOLDER, 5, 1)})


def _run(town_cadence: int, ticks: int) -> list:
    """Per tick: (treasury, building purses, open flags, shift counts, debts) under one profile."""
    cadence = SystemCadence(town_resolution=town_cadence, strategic_intelligence=10_000, world_dynamics=10_000)
    state, seen = _town(), []
    for tick in range(1, ticks + 1):
        state = replace(state, tick=tick)
        update = AuthoritativeApplyPipeline.refine(state, StateUpdate(), cadence=cadence)
        state = ApplyPath.apply_generation(state, update, next_tick=tick + 1, cadence=cadence)
        seen.append((tick, state.global_resources.get(KEY), tuple((b.inventory.gold, b.functional, b.maintenance_shifts_done) for _, b in sorted(state.buildings.items())),
                     tuple(sorted(state.owed))))
    return seen


@pytest.mark.parametrize("town_cadence", [3, 7, 10, 100])
def test_purses_debts_counts_and_closures_match_on_every_tick(town_cadence):
    ticks = 3 * upkeep_period_ticks()
    assert _run(town_cadence, ticks) == _run(1, ticks)


def test_nothing_moves_before_the_first_upkeep_tick():
    period = upkeep_period_ticks()
    seen = _run(1, period)
    assert seen[period - 2][1:] == (20.0, ((0, True, 1), (0, True, 0)), ("a",))
    assert seen[period - 1][3] == ()
