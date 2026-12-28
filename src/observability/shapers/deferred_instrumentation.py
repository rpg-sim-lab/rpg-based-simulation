"""Resource node event shaper."""
from __future__ import annotations

from typing import List

from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent


class DeferredInstrumentationShaper:
    """Closes Phase 1's deferrals for resource_node_depleted/regenerated/node_recharged.
    (`conservation_law_verified` is a separate, cross-shaper aggregation step in `run_shadow_shapers()`
    itself, not a single shaper's job — see there. `faction_extinct` needs the whole state before and
    after the tick, so it is derived in `src/observability/extraction/faction.py`, not here.)

    **Correction to Phase 1's own audit**: `resource_node_depleted`/`resource_node_regenerated`/
    `node_recharged` were classified "pure `resource_nodes` dict diff, no typed per-node record."
    This was wrong — `StateUpdate.node_updates: Dict[int, ResourceNodeUpdate]` (confirmed
    `src/core/updates.py:701-713`) already exists, with `charges_delta: int` giving exactly the
    signal needed (`new_charges = prior_node.remaining_charges + charges_delta`, same
    reconstruction pattern used throughout this epic). No new instrumentation needed after all —
    found by tracing the real mutation site (`src/engine/apply_plan.py:152-177`), not by trusting
    the earlier audit's classification.
    """

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        events: List[SimulationEvent] = []

        # resource_node_depleted / resource_node_regenerated / node_recharged
        prior_nodes = getattr(prior_state, "resource_nodes", None) or {}
        for node_id, n_upd in (getattr(update, "node_updates", None) or {}).items():
            prior_node = prior_nodes.get(node_id)
            if prior_node is None:
                continue
            charges_delta = getattr(n_upd, "charges_delta", 0)
            prior_charges = prior_node.remaining_charges
            new_charges = prior_charges + charges_delta
            if prior_charges > 0 and new_charges == 0:
                events.append(SimulationEvent(
                    event_type="resource_node_depleted", event_category="resource",
                    tick=tick, entity_id=None, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"node_id": node_id, "charges": 0, "max_charges": prior_node.max_charges},
                ))
            elif prior_charges == 0 and new_charges > 0:
                events.append(SimulationEvent(
                    event_type="resource_node_regenerated", event_category="resource",
                    tick=tick, entity_id=None, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"node_id": node_id, "charges": new_charges, "max_charges": prior_node.max_charges},
                ))
                events.append(SimulationEvent(
                    event_type="node_recharged", event_category="resource",
                    tick=tick, entity_id=None, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"node_id": node_id, "charges": new_charges},
                ))

        return events
