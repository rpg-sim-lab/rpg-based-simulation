# Compliance IDs: TOWN-015, TOWN-018, TOWN-019
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState
    from src.core.updates import StateUpdate
    from src.engine.cadence import SystemCadence


class TownResolutionSystem:
    """
    Authoritative handler for town territory resolution.
    """

    @staticmethod
    def resolve(state: AuthoritativeState, update: StateUpdate, cadence: SystemCadence | None = None) -> StateUpdate:
        """
        Count the production roles vacated in each region. It changes no body: ground in a town heals nobody (divergence 2.360).
        The count is taken in any world that has a town tile or a region; no town or region check changes it. ``cadence`` is not read: the pipeline
        runs this phase on the town cadence.
        Debts and building upkeep run on their own clock (`src.engine.town_upkeep`).
        """
        from src.domains.world_emergence.schema import WorldEventCategory

        if not state.town_tiles and not state.regions:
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

        return replace(update, metric_counters=new_metric_counters)
