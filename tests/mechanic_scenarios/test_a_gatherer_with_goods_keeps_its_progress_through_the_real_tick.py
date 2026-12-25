"""TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM: a gatherer that already carries an item keeps its gather across a twentieth tick.

A compiled human on a resource node holds an INTERACT task, carries one iron ore and starts three ticks before a multiple of 20. Real kernel, local and worker route.
Its progress never drops until the item lands. Control: the removed town fallback's interaction reset is staged back on the twentieth ticks, and the progress drops there.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import InventoryComponent, ItemStack
from src.core.updates import EntityUpdate, InteractionUpdate
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from tests.helpers import act_proposal_scenes as S

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("mechanic_scenario")]

CADENCE, START, LIMIT = 20, 17, 150


def _quantity(body) -> int:
    return sum(item.quantity for item in body.inventory.items)


def _gather(route: str) -> list[tuple[int, int, bool]]:
    """(tick, progress, item landed) after each tick, ending on the tick the item lands."""
    state, gatherer, _pos = S.gatherer(progress=0)
    loaded = replace(gatherer, inventory=InventoryComponent(items=[ItemStack(item_id="iron_ore", quantity=1)]),
                     interaction=replace(gatherer.interaction, start_tick=START))
    state = replace(state, tick=START, entities={loaded.id: loaded})
    assert state.town_tiles, "setup: the world has a town the removed fallback could have walked to"
    executor, manager = S.executor_for(route)
    kernel = Kernel(profile=S.PROD_SMALL, state=state, rng=DeterministicRNG(S.SEED), flags={"no_frame_pacing": True, "no_replay": True}, executor=executor)
    rows = []
    try:
        for _ in range(LIMIT):
            kernel.tick_once()
            body = kernel._state.entities[loaded.id]
            rows.append((kernel._state.tick, body.interaction.progress, _quantity(body) > 1))
            if rows[-1][2]:
                break
    finally:
        kernel.shutdown()
        if manager is not None:
            manager.shutdown()
    return rows


def _drops(rows) -> list[int]:
    """The ticks, before the item landed, on which the progress went down."""
    held = [(tick, progress) for tick, progress, landed in rows if not landed]
    return [tick for (_, before), (tick, after) in zip(held, held[1:]) if after < before]


@pytest.mark.parametrize("route", S.ROUTES)
def test_a_loaded_gatherer_lands_its_item_without_losing_progress(route):
    rows = _gather(route)

    assert rows[-1][2], f"no item landed: {rows}"
    assert rows[-1][0] > CADENCE and any(progress > 0 for tick, progress, _ in rows if tick < CADENCE), f"setup: the gather spans a twentieth tick: {rows}"
    assert _drops(rows) == [], rows


@pytest.mark.parametrize("route", S.ROUTES)
def test_control_with_the_removed_reset_staged_back_the_progress_drops(route, monkeypatch):
    real = StrategicIntelligenceSystem.fused_strategic_pass

    def with_reset(state, update, *args, **kwargs):
        out = real(state, update, *args, **kwargs)
        if state.tick % CADENCE:
            return out
        updates = dict(out.entity_updates)
        for entity_id, entity in state.entities.items():
            if entity.inventory.items:
                updates[entity_id] = replace(updates.get(entity_id) or EntityUpdate(entity_id=entity_id), interaction=InteractionUpdate(reset=True))
        return replace(out, entity_updates=updates)

    monkeypatch.setattr(StrategicIntelligenceSystem, "fused_strategic_pass", staticmethod(with_reset))

    rows = _gather(route)

    assert _drops(rows), f"the staged reset did not reach the gather: {rows}"
