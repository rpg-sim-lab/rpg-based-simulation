"""TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR: a gear errand that starts and ends, and what a buy paid, are events."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.models.inventory import ItemStack
from src.core.state import BuildingState, InventoryComponent
from src.core.strategic import (
    ErrandAct,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.core.updates import EntityUpdate, InventoryUpdate, StateUpdate, StrategicUpdate
from src.engine.economy import ResourceTransactionSystem
from src.engine.shop_purchase import plan_purchase
from src.observability.shapers.economy import EconomyShaper
from src.observability.shapers.strategy import StrategyShaper
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("unit")]


def _errand() -> ProjectState:
    leg = ObjectiveState(id="leg", kind=ObjectiveKind.REACH_LOCATION, target="shop", target_position=(5.0, 5.0),
                         status=ObjectiveStatus.ACTIVE, errand_act=ErrandAct.BUY.value)
    return ProjectState(id="gear", kind=GoalKind.GEAR.value, status=ProjectStatus.ACTIVE, objectives=[leg], active_objective_id="leg")


def _events(before: ProjectState | None, **change) -> list[tuple]:
    body = make_entity(1)
    body = replace(body, strategic=replace(body.strategic, projects={} if before is None else {before.id: before}))
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, strategic=StrategicUpdate(**change))})
    events = StrategyShaper().shape(make_state(entities=[body], tick=1), update, 2)
    return [(e.event_type, e.payload.get("reason")) for e in events if e.event_type.startswith("gear_errand_")]


def test_a_new_errand_is_started_once_and_a_kept_one_says_nothing() -> None:
    assert _events(None, projects_add_or_update=[_errand()]) == [("gear_errand_started", None)]
    assert _events(_errand(), projects_add_or_update=[_errand()]) == []


@pytest.mark.parametrize("end, status, reason", [
    (ProjectEnd.ARRIVED, ProjectStatus.COMPLETED, "arrived"),
    (ProjectEnd.DEATH, ProjectStatus.ABANDONED, "died"),
    (ProjectEnd.REFUSED, ProjectStatus.ABANDONED, "given_up"),
])
def test_an_ended_errand_says_why(end: ProjectEnd, status: ProjectStatus, reason: str) -> None:
    assert _events(_errand(), projects_add_or_update=[end_record(_errand(), status, end, 2)]) == [("gear_errand_ended", reason)]


def test_a_buy_names_its_own_item_and_coin_when_the_bag_and_purse_change_otherwise_that_tick() -> None:
    body = make_entity(1)
    body = replace(body, inventory=replace(body.inventory, gold=500, items=[]))
    shop = BuildingState(id=7, kind="shop", position=body.navigation.position, inventory=InventoryComponent(gold=250, items=[ItemStack("iron_sword", 1)]))
    state = replace(make_state(entities=[body], tick=1), buildings={shop.id: shop})
    intent = plan_purchase(state, body, shop, "iron_sword", 1)
    other = EntityUpdate(entity_id=1, inventory=InventoryUpdate(items_add=[ItemStack("wood", 3)], gold_delta=40), resource_transfers=[intent])

    update = ResourceTransactionSystem.resolve_all(state, StateUpdate(entity_updates={1: other}))
    events = EconomyShaper().shape(state, update, 2)

    (trade,) = [e for e in events if e.event_type == "shop_transaction"]
    assert trade.payload == {"kind": "SHOP_BUY", "item_ids": ["iron_sword"], "coin_paid": intent.gold_cost}
    assert update.merge(StateUpdate(transaction_trace=["x"])).purchase_notes == update.purchase_notes
