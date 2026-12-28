"""TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR: a gear errand that starts and ends, and what a buy paid, are events."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.intent_result import IntentResult
from src.core.models.inventory import ItemStack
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
    (ProjectEnd.ARRIVED, ProjectStatus.COMPLETED, "bought"),
    (ProjectEnd.REFUSED, ProjectStatus.ABANDONED, "given_up"),
])
def test_an_ended_errand_says_why(end: ProjectEnd, status: ProjectStatus, reason: str) -> None:
    assert _events(_errand(), projects_add_or_update=[end_record(_errand(), status, end, 2)]) == [("gear_errand_ended", reason)]


def test_a_buy_names_the_item_and_the_coin_paid() -> None:
    bought = IntentResult(transaction_id="t", accepted=True, reason=None, source_kind="SHOP_BUY", source_id=7)
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, intent_results=[bought],
                                                         inventory=InventoryUpdate(items_add=[ItemStack("iron_sword", 1)], gold_delta=-30))})
    events = EconomyShaper().shape(make_state(entities=[make_entity(1)], tick=1), update, 2)
    (trade,) = [e for e in events if e.event_type == "shop_transaction"]
    assert trade.payload == {"kind": "SHOP_BUY", "item_ids": ["iron_sword"], "coin_paid": 30}
