"""Faction event shaper."""
from __future__ import annotations

from typing import List

from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent
from src.observability.extraction.faction import tension_events


class FactionShaper:
    """FACTION domain shaper — diplomatic_transition, alliance_proposed, alliance_accepted,
    territory_ownership_changed, resource_seized, faction_tension_delta, war_declared,
    military_conflict_resolved, faction_trajectory_stagnant.

    Reads `update.faction_updates[]` (typed `FactionUpdate` records) and
    `update.world_events_add[]` (typed `WorldEvent` records) — the same mechanism
    `event_extractor.py` already uses (this domain was already closest to push-shaped).
    `alliance_proposed` additionally reads `prior_state.factions` for the pre-transition
    diplomatic state — available as `apply_generation()`'s own `prior_state` parameter, no new
    plumbing needed.

    Deliberately excluded (see epic investigation.md's event-coverage audit, not silently
    dropped):
    - faction_extinct — a full entity-census scan (iterates ALL of `current_state.entities` AND
      `prior_state.entities` to compute per-faction living-member counts), not a single
      update-record read at all.

    `faction_trajectory_stagnant` (TCK-20260806-SIMQ-FACTION-LIFECYCLE-TRAJECTORY): the first
    cross-tick state this shaper carries — every other event here is derived from a single tick's
    `FactionUpdate` alone. `_last_territory_change_tick`/`_emitted_stagnant` mirror
    `ProgressionShaper`'s own established per-run-state pattern; `reset_run_state()` must be
    wired into `Kernel.__init__` alongside the other stateful shapers.
    """

    _MILITARY_RESOLVED_CATEGORIES = ("TERRITORY_TRANSFERRED", "WAR_ENDED_EXHAUSTION")
    _FACTION_STAGNANT_TICKS = 300

    # Per-run tracking, NOT durable state — cleared via reset_run_state().
    _last_territory_change_tick: dict = {}
    _emitted_stagnant: set = set()

    @classmethod
    def reset_run_state(cls) -> None:
        """Clear transient per-run state. Call at run start (Kernel.__init__) and in test
        teardown."""
        cls._last_territory_change_tick.clear()
        cls._emitted_stagnant.clear()

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        # No volumization rule applies to FACTION's events (same confirmation as EconomyShaper).
        # `mode` accepted for EventShaper protocol conformance only.
        events: List[SimulationEvent] = []
        seen_diplo_pairs: set = set()
        tension_levels: dict = {}

        faction_upds = getattr(update, "faction_updates", None)
        if not isinstance(faction_upds, (list, tuple)):
            faction_upds = ()

        for upd in faction_upds:
            fid = upd.faction_id

            for other_fid, new_state in (upd.diplomatic_relations_set or {}).items():
                pair = frozenset({fid, other_fid})
                if pair in seen_diplo_pairs:
                    continue
                seen_diplo_pairs.add(pair)
                state_name = getattr(new_state, "name", str(new_state))
                events.append(SimulationEvent(
                    event_type="diplomatic_transition", event_category="faction",
                    tick=tick, entity_id=None, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"faction_id": fid, "target_faction_id": other_fid, "new_state": state_name},
                ))

                if state_name == "ALLIED":
                    prior_factions = getattr(prior_state, "factions", None) or {}
                    prior_faction_st = prior_factions.get(fid)
                    prior_diplo = (getattr(prior_faction_st, "diplomatic_relations", None) or {}) if prior_faction_st else {}
                    prior_rel = getattr(prior_diplo.get(other_fid), "name",
                                         str(prior_diplo.get(other_fid, "NEUTRAL")))
                    if prior_rel in ("NEUTRAL", "HOSTILE"):
                        events.append(SimulationEvent(
                            event_type="alliance_proposed", event_category="faction",
                            tick=tick, entity_id=None, severity="INFO",
                            source_system="event_shapers", message="",
                            payload={"proposing_faction": fid, "target_faction": other_fid,
                                     "prior_state": prior_rel, "tick": tick},
                        ))
                    events.append(SimulationEvent(
                        event_type="alliance_accepted", event_category="faction",
                        tick=tick, entity_id=None, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"faction_id": fid, "partner_id": other_fid},
                    ))

            # faction_territory_pct (TCK-20260807-FACTION-TERRITORY-PCT-PAYLOAD-GAP): reconstructed
            # from prior_state.factions[fid].territory + this tick's territory_add/territory_remove
            # deltas, over prior_state's own region count (region count itself doesn't change
            # tick-to-tick, so prior_state.regions is an equally valid denominator to current_state's
            # would be) -- same prior-snapshot-plus-delta reconstruction pattern this file already
            # establishes elsewhere (see module docstring / _current_leads()).
            _total_regions = len(getattr(prior_state, "regions", None) or {})
            _prior_faction_st = (getattr(prior_state, "factions", None) or {}).get(fid)
            _prior_territory = set(getattr(_prior_faction_st, "territory", None) or ())
            _curr_territory = (_prior_territory - set(upd.territory_remove or ())) | set(upd.territory_add or ())
            _territory_pct = (len(_curr_territory) / _total_regions) if _total_regions > 0 else 0.0
            for region_id in (upd.territory_add or ()):
                events.append(SimulationEvent(
                    event_type="territory_ownership_changed", event_category="faction",
                    tick=tick, entity_id=None, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"faction_id": fid, "region_id": region_id,
                             "faction_territory_pct": _territory_pct},
                ))
                if getattr(upd, "tension_delta", 0.0) > 0:
                    events.append(SimulationEvent(
                        event_type="resource_seized", event_category="faction",
                        tick=tick, entity_id=None, severity="WARNING",
                        source_system="event_shapers", message="",
                        payload={"faction_id": fid, "region_id": region_id, "tick": tick},
                    ))

            events.extend(tension_events(prior_state, upd, tick, tension_levels, "event_shapers"))

            # faction_trajectory_stagnant (TCK-20260806-SIMQ-FACTION-LIFECYCLE-TRAJECTORY):
            # mirrors WORLD's own trauma_hazard_broken pattern -- a trend flat (territory
            # unchanged) despite an active, ongoing related signal (diplomatic activity for the
            # same faction). Baseline initializes to first-observed tick, not 0, so a faction
            # first seen mid-run isn't immediately misclassified as stagnant.
            _has_territory_change = bool(upd.territory_add) or bool(upd.territory_remove)
            _has_diplo_activity = bool(upd.diplomatic_relations_set)
            if fid not in FactionShaper._last_territory_change_tick:
                FactionShaper._last_territory_change_tick[fid] = tick
            if _has_territory_change:
                FactionShaper._last_territory_change_tick[fid] = tick
            elif _has_diplo_activity and fid not in FactionShaper._emitted_stagnant:
                _since_change = tick - FactionShaper._last_territory_change_tick[fid]
                if _since_change > FactionShaper._FACTION_STAGNANT_TICKS:
                    FactionShaper._emitted_stagnant.add(fid)
                    events.append(SimulationEvent(
                        event_type="faction_trajectory_stagnant", event_category="faction",
                        tick=tick, entity_id=None, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"faction_id": fid, "ticks_since_territory_change": _since_change},
                    ))

        world_evts = getattr(update, "world_events_add", None)
        if not isinstance(world_evts, (list, tuple)):
            world_evts = ()

        for we in world_evts:
            cat = getattr(we, "category", None)
            cat_str = getattr(cat, "value", str(cat))
            if cat_str == "FACTION_WAR_DECLARED":
                events.append(SimulationEvent(
                    event_type="war_declared", event_category="faction",
                    tick=tick, entity_id=None, severity="CRITICAL",
                    source_system="event_shapers", message="",
                    payload={"faction_pair": str(getattr(we, "subject", ""))},
                ))
            elif cat_str in self._MILITARY_RESOLVED_CATEGORIES:
                events.append(SimulationEvent(
                    event_type="military_conflict_resolved", event_category="faction",
                    tick=tick, entity_id=None, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"subject": str(getattr(we, "subject", "")), "category": cat_str},
                ))

        return events
