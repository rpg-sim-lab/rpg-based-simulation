"""World dynamics event shaper."""
from __future__ import annotations

from typing import List

from src.core.species import occupation_of
from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate, decode_owner_faction_id_set
from src.domains.world_emergence.schema import WorldEventCategory
from src.observability.config import ObservabilityMode
from src.observability.entity_kind_constants import (
    BOSS_ENTITY_OCCUPATIONS,
    SPAWN_CADENCE_EXCLUDED_OCCUPATIONS,
)
from src.observability.events import SimulationEvent
from src.observability.extraction.combat import (
    real_combat_update as _real_combat_update,
)
from src.observability.lifecycle_payloads import (
    birth_payload,
    mortality_payload,
    reportable_removal,
    spawn_source_of,
)


class WorldDynamicsShaper:
    """WORLD dynamics (+ demographic + NARRATIVE co-fire) domain shaper — demographic_birth,
    demographic_mortality, ecology_cycle_completed, spawn_cadence_fired, threat_evolved,
    building_sabotaged, region_ownership_changed, region_transformed, region_trauma_delta,
    calamity_spawned, boss_spawned, raid_party_spawned, narrative_milestone,
    world_emergence_event.

    Confirmed against `event_extractor.py:130-159,889-1030,1108-1186` — every event reads a typed
    `StateUpdate` field directly (`entities_add`/`entities_remove`, `world_updates`,
    `building_updates`, `last_calamity_tick_set`, `world_events_add`), the same
    `world_events_add` record `FactionShaper` already reads for `war_declared`/
    `military_conflict_resolved` — `narrative_milestone`/`world_emergence_event` were left
    "out of migration scope" by Phase 1 (COMBAT/ECONOMY/FACTION only), not because they weren't
    push-ready, just because they weren't that ticket's domain.

    `demographic_mortality` closes a Phase 1 deferral (`INFRA-324`'s original "despawn branch,
    broader than combat" classification) — `StateUpdate.entities_remove` plus the already-shared
    `_real_combat_update` gives the same "despawn without a combat attacker" signal without
    needing full-state absence-checking.

    `building_sabotaged` substitutes `prior_state` for the old extractor's `current_state` in its
    `Kernel.get_building_region()` call — building positions are durable/stable
    (sabotage only changes HP, never position), so a prior-tick lookup is equivalent, confirmed by
    reading `SpatialQueryService.get_building_region()`'s own implementation (reads
    `state.buildings`, not anything sabotage would have changed).
    """

    _MILITARY_RESOLVED = frozenset({
        WorldEventCategory.TERRITORY_TRANSFERRED,
        WorldEventCategory.WAR_ENDED_EXHAUSTION,
    })
    _BOSS_KINDS = BOSS_ENTITY_OCCUPATIONS

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        # No volumization rule applies to any of this shaper's events. `mode` accepted for
        # protocol conformance only.
        events: List[SimulationEvent] = []

        # demographic_mortality / demographic_birth — StateUpdate.entities_remove/entities_add
        entity_updates = getattr(update, "entity_updates", None) or {}
        for rem_eid in sorted(getattr(update, "entities_remove", None) or [], key=lambda _id: _id):
            prior_ent = prior_state.entities.get(rem_eid)
            if not reportable_removal(prior_ent):
                continue
            e_upd = entity_updates.get(rem_eid)
            if _real_combat_update(e_upd) is not None:
                continue
            events.append(SimulationEvent(
                event_type="demographic_mortality", event_category="lifecycle",
                tick=tick, entity_id=rem_eid, severity="INFO",
                source_system="event_shapers", message="",
                payload=mortality_payload(prior_ent),
            ))
        for new_ent in (getattr(update, "entities_add", None) or []):
            kind = getattr(new_ent, "kind", None)
            occupation = occupation_of(new_ent)
            new_eid = getattr(new_ent, "id", None)
            events.append(SimulationEvent(
                event_type="demographic_birth", event_category="lifecycle",
                tick=tick, entity_id=new_eid, severity="INFO",
                source_system="event_shapers", message="",
                payload=birth_payload(new_ent, spawn_source_of(update, new_eid)),
            ))
            if occupation in self._BOSS_KINDS:
                events.append(SimulationEvent(
                    event_type="boss_spawned", event_category="lifecycle",
                    tick=tick, entity_id=new_eid, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"kind": kind},
                ))
                events.append(SimulationEvent(
                    event_type="narrative_milestone", event_category="lifecycle",
                    tick=tick, entity_id=new_eid, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"milestone": "first_boss_spawned", "kind": kind},
                ))
            elif occupation == "goblin_raider":
                events.append(SimulationEvent(
                    event_type="raid_party_spawned", event_category="lifecycle",
                    tick=tick, entity_id=new_eid, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"kind": kind},
                ))

        # ecology_cycle_completed — tick-modulo sweep, stable region set (no update dependency)
        if tick % 200 == 0:
            for r_id, region in (prior_state.regions or {}).items():
                events.append(SimulationEvent(
                    event_type="ecology_cycle_completed", event_category="region",
                    tick=tick, entity_id=None, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"region_id": r_id, "cycle_type": getattr(region, "kind", "unknown"),
                             "net_pressure_delta": 0.0},
                ))

        # spawn_cadence_fired — tick-modulo + non-boss entities_add
        if tick % 50 == 0:
            spawned = [e for e in (getattr(update, "entities_add", None) or [])
                       if occupation_of(e) not in SPAWN_CADENCE_EXCLUDED_OCCUPATIONS]
            if spawned:
                events.append(SimulationEvent(
                    event_type="spawn_cadence_fired", event_category="lifecycle",
                    tick=tick, entity_id=None, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"spawned_count": len(spawned), "tick": tick},
                ))

        # World dynamics events from StateUpdate.world_updates
        for rid, w_upd in (getattr(update, "world_updates", None) or {}).items():
            if getattr(w_upd, "trauma_delta", 0.0) != 0.0:
                events.append(SimulationEvent(
                    event_type="region_trauma_delta", event_category="region",
                    tick=tick, entity_id=None, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"region_id": rid, "delta": w_upd.trauma_delta},
                ))

            prior_region = getattr(prior_state, "regions", {}).get(rid) if prior_state else None
            if prior_region is not None:
                try:
                    prior_trauma = float(getattr(prior_region, "trauma_score", 0.0))
                    trauma_delta = float(getattr(w_upd, "trauma_delta", 0.0))
                    new_trauma = prior_trauma + trauma_delta
                    for threshold in (25.0, 50.0, 75.0, 100.0):
                        if prior_trauma < threshold <= new_trauma:
                            events.append(SimulationEvent(
                                event_type="threat_evolved", event_category="region",
                                tick=tick, entity_id=None, severity="WARNING",
                                source_system="event_shapers", message="",
                                payload={"region_id": rid, "threshold": threshold,
                                         "prior_trauma": round(prior_trauma, 2),
                                         "new_trauma": round(new_trauma, 2)},
                            ))
                            break
                except (TypeError, ValueError):
                    pass

            if getattr(w_upd, "owner_faction_id_set", None) is not None:
                events.append(SimulationEvent(
                    event_type="region_ownership_changed", event_category="region",
                    tick=tick, entity_id=None, severity="WARNING",
                    source_system="event_shapers", message="",
                    # TCK-20261003-REGION-OWNER-NONE-SENTINEL-PERSISTED-RAW: decode the
                    # unowned sentinel so a liberation reports "None", not a literal "-1".
                    payload={"region_id": rid,
                             "new_owner": str(decode_owner_faction_id_set(w_upd.owner_faction_id_set))},
                ))
            if getattr(w_upd, "kind_set", None) is not None:
                events.append(SimulationEvent(
                    event_type="region_transformed", event_category="region",
                    tick=tick, entity_id=None, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"region_id": rid, "new_kind": w_upd.kind_set},
                ))

        # building_sabotaged — hp_delta < 0 discriminates sabotage from insolvency writes (which
        # only ever set functional_set=False, never hp_delta)
        for b_id, b_upd in (getattr(update, "building_updates", None) or {}).items():
            if getattr(b_upd, "hp_delta", 0.0) is not None and getattr(b_upd, "hp_delta", 0.0) < 0:
                from src.engine.kernel import Kernel
                region = Kernel.get_building_region(prior_state, b_id) if prior_state else None
                events.append(SimulationEvent(
                    event_type="building_sabotaged", event_category="region",
                    tick=tick, entity_id=None, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"building_id": b_id, "hp_delta": b_upd.hp_delta,
                             "region_id": region.id if region else None},
                ))

        # calamity_spawned
        if getattr(update, "last_calamity_tick_set", None) == prior_state.tick:
            events.append(SimulationEvent(
                event_type="calamity_spawned", event_category="lifecycle",
                tick=tick, entity_id=None, severity="CRITICAL",
                source_system="event_shapers", message="",
                payload={"tick": tick},
            ))

        # NARRATIVE: world_emergence_event (every WorldEvent) + narrative_milestone (war/sovereignty)
        world_evts = getattr(update, "world_events_add", None)
        if not isinstance(world_evts, (list, tuple)):
            world_evts = ()
        for we in world_evts:
            cat = getattr(we, "category", None)
            events.append(SimulationEvent(
                event_type="world_emergence_event", event_category="lifecycle",
                tick=tick, entity_id=None, severity="INFO",
                source_system="event_shapers", message="",
                payload={"category": str(cat) if cat else "",
                         "region_id": str(getattr(we, "region_id", "") or ""),
                         "subject": str(getattr(we, "subject", "") or "")},
            ))
            if cat == WorldEventCategory.FACTION_WAR_DECLARED:
                events.append(SimulationEvent(
                    event_type="narrative_milestone", event_category="lifecycle",
                    tick=tick, entity_id=None, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"milestone": "first_war", "subject": str(getattr(we, "subject", "") or "")},
                ))
            elif cat == WorldEventCategory.SOVEREIGNTY_SHIFT:
                events.append(SimulationEvent(
                    event_type="narrative_milestone", event_category="lifecycle",
                    tick=tick, entity_id=None, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"milestone": "first_sovereignty_transfer",
                             "region_id": str(getattr(we, "region_id", "") or "")},
                ))

        return events
