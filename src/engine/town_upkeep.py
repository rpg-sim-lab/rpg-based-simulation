# Compliance IDs: TOWN-015, TOWN-018, TOWN-019
"""A town's debts and building upkeep, on the world's own clock: every ``upkeep_period_ticks`` of game time (data), whatever the run profile."""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Dict, List, NamedTuple, Optional

from src.core.enums import Faction
from src.core.treasury import treasury_key
from src.core.updates import BuildingUpdate, EntityUpdate, InventoryUpdate
from src.engine.spatial_query import SpatialQueryService
from src.engine.upkeep_settings import upkeep_period_ticks
from src.engine.work_shift import WAGE_GOLD

if TYPE_CHECKING:
    from src.core.state import (
        AuthoritativeState,
        BuildingState,
        EntityState,
        OwedRecord,
    )
    from src.core.updates import StateUpdate


FACTION_KEYS: Dict[int, str] = {f: treasury_key(f) for f in Faction}  # RegionState.owner_faction_id is an int; one key scheme (src/core/treasury.py)


class _Staged(NamedTuple):
    """This tick's staged changes, filled in place."""
    entity_updates: Dict[int, EntityUpdate]
    resource_updates: Dict[str, float]
    building_updates: Dict[int, BuildingUpdate]
    owed_remove: List[str]


class TownUpkeepSystem:
    """Authoritative handler for debts, the maintenance-shift count and treasury top-ups."""

    @staticmethod
    def resolve(state: AuthoritativeState, update: StateUpdate, period_ticks: Optional[int] = None) -> StateUpdate:
        """``update`` with this tick's upkeep merged in; unchanged off the period. ``period_ticks`` None reads the world data."""
        if not state.town_tiles and not state.regions:
            return update
        period = upkeep_period_ticks() if period_ticks is None else period_ticks
        if state.tick % period != 0:
            return update

        # Upkeep (EXCH-02, decisions 51 and 58). There is no periodic levy and no coin is minted here: each building meets its upkeep from its own purse (the coin
        # leaves it only as wages, work_shift.py, and tax); the treasury of the faction that holds the ground tops up only a shortfall. A building
        # neither can pay is disabled and offers no work; it opens again when it can pay.
        staged = _Staged(dict(update.entity_updates), dict(update.resource_updates), dict(update.building_updates), list(update.owed_remove))
        _pay_debts(state.owed, state.entities, state.global_resources, staged)
        _upkeep_buildings(state, state.buildings, state.global_resources, staged)
        return replace(update, entity_updates=staged.entity_updates, resource_updates=staged.resource_updates, building_updates=staged.building_updates,
                       owed_remove=staged.owed_remove)


def _pay_debts(owed: Dict[str, "OwedRecord"], entities: Dict[int, "EntityState"], treasury_balances: Dict[str, float], staged: _Staged) -> None:
    """Debts first (decision 58): a treasury pays what it owes, oldest first, before it spends on upkeep; the queue waits at the first
    debt it cannot meet. A creditor that has died is written off (no coin moves: it would have nobody to receive it)."""
    for rec in sorted(owed.values(), key=lambda o: (o.posted_tick, o.id)):
        if rec.id in staged.owed_remove:
            continue
        creditor = entities.get(rec.creditor_id)
        if creditor is None or not creditor.combat.alive:
            staged.owed_remove.append(rec.id)
            continue
        key = FACTION_KEYS[rec.debtor_faction]
        if treasury_balances.get(key, 0.0) + staged.resource_updates.get(key, 0.0) < rec.amount:
            break
        staged.resource_updates[key] = staged.resource_updates.get(key, 0.0) - rec.amount
        held = staged.entity_updates.get(rec.creditor_id, EntityUpdate(entity_id=rec.creditor_id))
        credit = InventoryUpdate(gold_delta=rec.amount)
        staged.entity_updates[rec.creditor_id] = replace(held, inventory=held.inventory.merge(credit) if held.inventory else credit)
        staged.owed_remove.append(rec.id)


def _upkeep_buildings(state: "AuthoritativeState", buildings: Dict[int, "BuildingState"], treasury_balances: Dict[str, float], staged: _Staged) -> None:
    """The new period's shift counts, then each held, standing building's upkeep, in id order."""
    for b_id in sorted(buildings):
        building = buildings[b_id]
        if building.maintenance_shifts_done:  # a new upkeep period: the count of maintenance shifts starts again (EXCH-02, ruling 61)
            reset = BuildingUpdate(building_id=b_id, maintenance_shifts_done_set=0)
            held_building = staged.building_updates.get(b_id)
            staged.building_updates[b_id] = held_building.merge(reset) if held_building is not None else reset
        if not building.functional and building.hp <= 0:
            continue  # wrecked (sabotage), not merely unpaid: upkeep does not reopen a ruin
        region = SpatialQueryService.get_building_region(state, b_id)
        if not (region and region.owner_faction_id is not None):
            continue
        _meet_upkeep(building, FACTION_KEYS[region.owner_faction_id], treasury_balances, staged.resource_updates, staged.building_updates)


def _meet_upkeep(building: "BuildingState", key: str, treasury_balances: Dict[str, float], resource_updates: Dict[str, float],
                 building_updates: Dict[int, BuildingUpdate]) -> None:
    """One building's upkeep (decision 58, ruling 61): met from its OWN purse, which is only checked (nothing is paid out to a payee); the owning
    treasury (`key`) tops up ONLY a shortfall; a building neither can pay is closed, and it reopens when it can."""
    shortfall = max(0, building.maintenance_shifts_needed * WAGE_GOLD - building.inventory.gold)  # upkeep is shifts times the wage (ruling 66)
    b_upd = building_updates.get(building.id, BuildingUpdate(building_id=building.id))
    if shortfall and treasury_balances.get(key, 0.0) + resource_updates.get(key, 0.0) < shortfall:
        building_updates[building.id] = replace(b_upd, functional_set=False)
        return
    if shortfall:
        resource_updates[key] = resource_updates.get(key, 0.0) - shortfall
        credit = InventoryUpdate(gold_delta=shortfall)
        b_upd = replace(b_upd, inventory=b_upd.inventory.merge(credit) if b_upd.inventory else credit)
    if not building.functional:
        b_upd = replace(b_upd, functional_set=True)  # paid: a closed but standing building opens again
    if shortfall or not building.functional:
        building_updates[building.id] = b_upd
