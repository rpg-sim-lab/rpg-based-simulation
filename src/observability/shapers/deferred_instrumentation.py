"""Resource node and faction extinction event shaper."""
from __future__ import annotations

from typing import Any, List

from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent


class DeferredInstrumentationShaper:
    """Closes Phase 1's remaining 3 deferrals — resource_node_depleted/regenerated/
    node_recharged, faction_extinct. (`conservation_law_verified` is a separate, cross-shaper
    aggregation step in `run_shadow_shapers()` itself, not a single shaper's job — see there.)

    **Correction to Phase 1's own audit**: `resource_node_depleted`/`resource_node_regenerated`/
    `node_recharged` were classified "pure `resource_nodes` dict diff, no typed per-node record."
    This was wrong — `StateUpdate.node_updates: Dict[int, ResourceNodeUpdate]` (confirmed
    `src/core/updates.py:701-713`) already exists, with `charges_delta: int` giving exactly the
    signal needed (`new_charges = prior_node.remaining_charges + charges_delta`, same
    reconstruction pattern used throughout this epic). No new instrumentation needed after all —
    found by tracing the real mutation site (`src/engine/apply_plan.py:152-177`), not by trusting
    the earlier audit's classification.

    `faction_extinct` genuinely needs a full-population reconstruction (not a single per-entity
    update read) — same cost profile as the old extractor's own full census scan, just
    reconstructed from `prior_state.entities` + this tick's `entities_add`/`entities_remove`/
    `entity_updates` deltas instead of reading `current_state.entities` directly. **Faithfully
    reproduces a real, pre-existing quirk in the old extractor rather than silently fixing it**:
    `event_extractor.py`'s own HP-alive check reads `getattr(entity, "hp", None)` — but
    `EntityState` has no top-level `hp` attribute (only `entity.combat.hp`), so that check is
    dead code, always `True`, for every entity. Dead bodies stay in `state.entities` and there is no
    alive check here; `faction_extinct` cannot report a faction whose members all died, see
    TCK-20261225-A-FACTION-WHOSE-LAST-MEMBER-DIES-IS-REPORTED-EXTINCT. This shaper reproduces the
    *actual* behavior (entity presence + faction match only, no HP check) rather than the *documented
    intent* (HP-alive check) — fixing it is out of this migration ticket's scope.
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

        # faction_extinct — full-population reconstruction, gated the same way the old extractor
        # is (only when faction_updates present this tick).
        faction_upds = getattr(update, "faction_updates", None)
        if isinstance(faction_upds, list) and faction_upds:
            entity_updates = getattr(update, "entity_updates", None) or {}
            removed = set(getattr(update, "entities_remove", None) or [])
            added = getattr(update, "entities_add", None) or []

            def _current_faction(eid: int, prior_ent: Any) -> Any:
                e_upd = entity_updates.get(eid)
                id_upd = getattr(e_upd, "identity", None) if e_upd is not None else None
                new_faction = getattr(id_upd, "faction_set", None) if id_upd is not None else None
                return new_faction if new_faction is not None else getattr(getattr(prior_ent, "identity", None), "faction", None)

            living_faction_ids: set = set()
            for eid, prior_ent in prior_state.entities.items():
                if eid in removed:
                    continue
                fac = _current_faction(eid, prior_ent)
                if fac is not None:
                    living_faction_ids.add(str(fac))
            for new_ent in added:
                fac = getattr(getattr(new_ent, "identity", None), "faction", None)
                if fac is not None:
                    living_faction_ids.add(str(fac))

            prior_living_faction_ids: set = set()
            for prior_ent in prior_state.entities.values():
                fac = getattr(getattr(prior_ent, "identity", None), "faction", None)
                if fac is not None:
                    prior_living_faction_ids.add(str(fac))

            for fid in (getattr(prior_state, "factions", None) or {}).keys():
                if str(fid) in living_faction_ids:
                    continue
                if str(fid) in prior_living_faction_ids:
                    events.append(SimulationEvent(
                        event_type="faction_extinct", event_category="faction",
                        tick=tick, entity_id=None, severity="WARNING",
                        source_system="event_shapers", message="",
                        payload={"faction_id": str(fid)},
                    ))

        return events
