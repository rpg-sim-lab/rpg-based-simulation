# Compliance IDs: TOWN-015, TOWN-018, TOWN-019
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from src.core.updates import (
    CombatUpdate,
    EntityUpdate,
)
from src.engine.biological_needs import hunger_after_accrual
from src.engine.cadence import should_run
from src.engine.starvation import STARVING_LINE

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate
    from src.engine.cadence import SystemCadence

PASSIVE_HEAL_AMT = 1  # HP a hurt body on a town tile regains on each town-resolution pass


def _town_heal_update(entity: "EntityState", ent_upd: EntityUpdate, tick: int, cadence: "SystemCadence") -> "EntityUpdate | None":
    """The entity's update with the town-tile heal merged in, or None when it is not healed. Nothing heals at or past the starving line (D36, D42), the one line
    natural healing and the starvation drain use, read as the hunger the apply step will test (``_hunger_when_applied``)."""
    if entity.combat.hp >= entity.combat.max_hp or _hunger_when_applied(entity, tick, cadence) >= STARVING_LINE:
        return None
    cb_upd = ent_upd.combat or CombatUpdate()
    return replace(ent_upd, combat=cb_upd.merge(CombatUpdate(hp_delta=PASSIVE_HEAL_AMT)))


class TownResolutionSystem:
    """
    Authoritative handler for town territory resolution.
    Optimized v2: Uses spatial indexing and caches to avoid O(N*M) bottlenecks.
    """

    @staticmethod
    def resolve(state: AuthoritativeState, update: StateUpdate, cadence: SystemCadence | None = None) -> StateUpdate:
        """
        Detect entities in town and apply general passive laws (Healing).
        Debts and building upkeep run on their own clock (`src.engine.town_upkeep`).
        """
        from src.domains.world_emergence.schema import WorldEventCategory
        from src.engine.cadence import SystemCadence as DefaultCadence
        from src.engine.spatial_query import SpatialQueryService

        cadence = cadence or DefaultCadence()

        refined_entity_updates = dict(update.entity_updates)

        # 1. Early exits
        has_town = len(state.town_tiles) > 0
        has_regions = len(state.regions) > 0

        if not has_town and not has_regions:
            return update

        # Economic Vacancy Signal consumer (TCK-20260903-ECONOMIC-VACANCY-SIGNAL, PP-20). Reads
        # the previous tick's already-applied, bounded window (src/engine/apply.py:335-338), same
        # one-tick-lag law as FactionAwarenessService.compute_tension_updates. Purely additive
        # metrics -- deliberately does not touch BuildingState.functional or gate
        # BlacksmithSystem.enforce, preserving TOWN-017's verified P0 parity entry.
        new_metric_counters = dict(update.metric_counters)
        for event in getattr(state, "recent_world_events", []):
            if event.category != WorldEventCategory.PRODUCTION_ROLE_VACATED:
                continue
            key = f"economic_vacancy_detected_region_{event.region_id}"
            new_metric_counters[key] = new_metric_counters.get(key, 0) + 1

        # 2. Constants & Caches
        # On every second town pass every body is read, not only the dirty ones (decides who the heal and the suppression see).
        is_full_scan_pass = (state.tick % (cadence.town_resolution * 2) == 0)

        # Pre-filter regions with effects
        regions_with_effects = [r for r in state.regions.values() if r.owner_faction_id is not None or r.suppression_active]
        has_regional_effects = len(regions_with_effects) > 0

        # 3. Entity Loop (Town & Regional Effects)
        # Optimization: Only process entities currently in town OR affected by regions
        # On a full-scan pass we must check everyone in regions.
        from src.core.dirty import get_relevant_entity_ids
        if not is_full_scan_pass:
            candidate_ids = get_relevant_entity_ids(state, update, "town")
        else:
            candidate_ids = state.entities.keys()
        
        for e_id in candidate_ids:
            entity = state.entities.get(e_id)
            if not entity or not entity.combat.alive or not entity.lifecycle.active:
                continue

            ent_upd = refined_entity_updates.get(e_id, EntityUpdate(entity_id=e_id))
            pos = entity.navigation.position
            if ent_upd.new_position:
                pos = ent_upd.new_position
            
            # --- Part A: Town Logic (Healing). Building services (bed, meal, sale) land with their action: building_services.py ---
            tile_pos = (int(pos[0]), int(pos[1]))
            if tile_pos in state.town_tiles:
                healed = _town_heal_update(entity, ent_upd, state.tick, cadence)
                if healed is not None:
                    ent_upd = healed
                    refined_entity_updates[e_id] = ent_upd

            # --- Part B: Regional Effects (Tax, Suppression) ---
            if has_regional_effects:
                region = SpatialQueryService.get_region_at(state, pos)
                if region:
                    # Suppression
                    if region.suppression_active and entity.identity.faction != region.owner_faction_id:
                        cb_upd = ent_upd.combat or CombatUpdate()
                        ent_upd = replace(ent_upd,
                            combat=cb_upd.merge(CombatUpdate(
                                atk_delta=int(entity.combat.atk * -0.2),
                                def_delta=int(entity.combat.def_stat * -0.2),
                                speed_delta=int(entity.combat.speed * -0.1)
                            ))
                        )
                        refined_entity_updates[e_id] = ent_upd

        return replace(update,
            entity_updates=refined_entity_updates,
            metric_counters=new_metric_counters,
        )


def _hunger_when_applied(entity: "EntityState", tick: int, cadence: "SystemCadence") -> float:
    """The hunger the apply path will test the starving drain against for this update: the apply tick (``tick + 1``) accrues one biological step first
    (``ApplyPath._compute_entity_changes``), so a body that crosses the starving line on that tick must not be healed on it. Same expression as the apply path."""
    if should_run(tick + 1, None, cadence.biological):
        return hunger_after_accrual(entity, cadence.biological)
    return entity.biological.hunger
