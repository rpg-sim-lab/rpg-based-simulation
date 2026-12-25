# Compliance IDs: TOWN-015, TOWN-018, TOWN-019
"""A town's debts and building upkeep, on the world's own clock: every ``upkeep_period_ticks`` of game time (data), whatever the run profile."""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Dict, Optional

from src.core.enums import Faction
from src.core.treasury import treasury_key
from src.core.updates import (
    BuildingUpdate,
    EntityUpdate,
    InventoryUpdate,
)
from src.engine.upkeep_settings import upkeep_period_ticks
from src.engine.work_shift import WAGE_GOLD

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, BuildingState
    from src.core.updates import StateUpdate


class TownUpkeepSystem:
    """Authoritative handler for debts, the maintenance-shift count and treasury top-ups."""

    @staticmethod
    def resolve(state: AuthoritativeState, update: StateUpdate, period_ticks: Optional[int] = None) -> StateUpdate:
        """``update`` with this tick's upkeep merged in; unchanged off the period. ``period_ticks`` None reads the world data."""
        from src.engine.spatial_query import SpatialQueryService

        if not state.town_tiles and not state.regions:
            return update
        period = upkeep_period_ticks() if period_ticks is None else period_ticks
        if state.tick % period != 0:
            return update

        # 4. Upkeep (EXCH-02, decisions 51 and 58). There is no periodic levy and no coin is minted here: each building meets its upkeep from its own purse (the coin
        # leaves it only as wages, work_shift.py, and tax); the treasury of the faction that holds the ground tops up only a shortfall. A building
        # neither can pay is disabled and offers no work; it opens again when it can pay.
        faction_keys: Dict[int, str] = {f: treasury_key(f) for f in Faction}  # RegionState.owner_faction_id is an int; one key scheme (src/core/treasury.py)
        refined_entity_updates = dict(update.entity_updates)
        new_resource_updates = dict(update.resource_updates)
        refined_building_updates = dict(update.building_updates)
        new_owed_remove = list(update.owed_remove)
        # Debts first (decision 58): a treasury pays what it owes, oldest first, before it spends on upkeep; the queue waits at the first
        # debt it cannot meet. A creditor that has died is written off (no coin moves: it would have nobody to receive it).
        for rec in sorted(state.owed.values(), key=lambda o: (o.posted_tick, o.id)):
            if rec.id in new_owed_remove:
                continue
            creditor = state.entities.get(rec.creditor_id)
            if creditor is None or not creditor.combat.alive:
                new_owed_remove.append(rec.id)
                continue
            key = faction_keys[rec.debtor_faction]
            if state.global_resources.get(key, 0.0) + new_resource_updates.get(key, 0.0) < rec.amount:
                break
            new_resource_updates[key] = new_resource_updates.get(key, 0.0) - rec.amount
            held = refined_entity_updates.get(rec.creditor_id, EntityUpdate(entity_id=rec.creditor_id))
            credit = InventoryUpdate(gold_delta=rec.amount)
            refined_entity_updates[rec.creditor_id] = replace(held, inventory=held.inventory.merge(credit) if held.inventory else credit)
            new_owed_remove.append(rec.id)

        for b_id in sorted(state.buildings):
            building = state.buildings[b_id]
            if building.maintenance_shifts_done:  # a new upkeep period: the count of maintenance shifts starts again (EXCH-02, ruling 61)
                reset = BuildingUpdate(building_id=b_id, maintenance_shifts_done_set=0)
                held_building = refined_building_updates.get(b_id)
                refined_building_updates[b_id] = held_building.merge(reset) if held_building is not None else reset
            if not building.functional and building.hp <= 0:
                continue  # wrecked (sabotage), not merely unpaid: upkeep does not reopen a ruin
            region = SpatialQueryService.get_building_region(state, b_id)
            if not (region and region.owner_faction_id is not None):
                continue
            fid = region.owner_faction_id
            key = faction_keys[fid]
            _meet_upkeep(building, key, state.global_resources, new_resource_updates, refined_building_updates)

        return replace(update,
            entity_updates=refined_entity_updates,
            resource_updates=new_resource_updates,
            building_updates=refined_building_updates,
            owed_remove=new_owed_remove,
        )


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
