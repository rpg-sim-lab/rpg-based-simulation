"""TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM: a gatherer that already carries an item keeps its gather across a twentieth tick.

A compiled human on a resource node holds an INTERACT task, carries one iron ore and starts three ticks before a multiple of 20. Real kernel, local and worker route.
It keeps the one record it started until the item lands. Control: a stop is staged back on the twentieth ticks, where the removed town fallback acted, and the record is lost there.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.busy import STOP_ACTION_KEY
from src.core.state import InventoryComponent, ItemStack
from src.core.updates import EntityUpdate, TaskUpdate
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from tests.helpers import act_proposal_scenes as S
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("mechanic_scenario")]

CADENCE, START, LIMIT = 20, 17, 150


def _quantity(body) -> int:
    return sum(item.quantity for item in body.inventory.items)


def _gather(route: str) -> list[tuple]:
    """(tick, the record's start tick or None, item landed) after each tick, ending on the tick the item lands."""
    state, gatherer, _pos = S.gatherer(working=False)
    loaded = replace(gatherer, inventory=InventoryComponent(items=[ItemStack(item_id="iron_ore", quantity=1)]))
    state = replace(state, tick=START, entities={loaded.id: loaded})
    assert state.town_tiles, "setup: the world has a town the removed fallback could have walked to"

    def read(now) -> tuple:
        body = now.entities[loaded.id]
        return now.tick, None if body.action is None else body.action.since_tick, _quantity(body) > 1

    executor, manager = S.executor_for(route)
    try:
        run = run_scenario(state, ticks=LIMIT, seed=S.SEED, observe=lambda _: None, trace=read, until=lambda now: read(now)[2],
                           flags={"no_frame_pacing": True, "no_replay": True}, executor=lambda: executor)
    finally:
        if manager is not None:
            manager.shutdown()
    return list(run.trace)


def _lost(rows) -> list[int]:
    """The ticks, before the item landed, on which a running record was gone or started over."""
    held = [(tick, since) for tick, since, landed in rows if not landed]
    return [tick for (_, before), (tick, after) in zip(held, held[1:]) if before is not None and after != before]


@pytest.mark.parametrize("route", S.ROUTES)
def test_a_loaded_gatherer_lands_its_item_without_losing_its_record(route):
    rows = _gather(route)

    assert rows[-1][2], f"no item landed: {rows}"
    assert rows[-1][0] > CADENCE and any(since is not None for tick, since, _ in rows if tick < CADENCE), f"setup: the gather spans a twentieth tick: {rows}"
    assert _lost(rows) == [], rows


@pytest.mark.parametrize("route", S.ROUTES)
def test_control_with_a_stop_staged_back_the_record_is_lost(route, monkeypatch):
    real = StrategicIntelligenceSystem.fused_strategic_pass

    def with_stop(state, update, *args, **kwargs):
        out = real(state, update, *args, **kwargs)
        if state.tick % CADENCE:
            return out
        updates = dict(out.entity_updates)
        for entity_id, entity in state.entities.items():
            if entity.inventory.items:
                updates[entity_id] = replace(updates.get(entity_id) or EntityUpdate(entity_id=entity_id), task=TaskUpdate(payload_set={STOP_ACTION_KEY: True}))
        return replace(out, entity_updates=updates)

    monkeypatch.setattr(StrategicIntelligenceSystem, "fused_strategic_pass", staticmethod(with_stop))

    rows = _gather(route)

    assert _lost(rows), f"the staged stop did not reach the gather: {rows}"
