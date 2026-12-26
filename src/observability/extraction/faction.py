"""Faction events: diplomacy, territory, tension, world-event wars and extinction."""

from __future__ import annotations

from typing import Any

from src.core.faction_thresholds import DEFEND_BORDER_TENSION
from src.observability.events import SimulationEvent
from src.observability.extraction.context import ExtractContext


def _alliance_events(ctx: ExtractContext, fid: Any, other_fid: Any) -> list[SimulationEvent]:
    """alliance_proposed and alliance_accepted for a new ALLIED state."""
    tick = ctx.tick
    prior_state = ctx.prior_state
    events: list[SimulationEvent] = []
    # alliance_proposed: fires when prior state was NEUTRAL/HOSTILE (proposal preceded acceptance)
    _prior_factions = getattr(prior_state, "factions", {}) or {}
    _prior_faction_st = _prior_factions.get(fid)
    _prior_diplo = (getattr(_prior_faction_st, "diplomatic_relations", {}) or {}) if _prior_faction_st else {}
    _prior_rel = getattr(_prior_diplo.get(other_fid), "name",
                         str(_prior_diplo.get(other_fid, "NEUTRAL")))
    if _prior_rel in ("NEUTRAL", "HOSTILE"):
        events.append(SimulationEvent(
            event_type="alliance_proposed", event_category="faction",
            tick=tick, entity_id=None, severity="INFO",
            source_system="event_extractor", message="",
            payload={"proposing_faction": fid, "target_faction": other_fid,
                     "prior_state": _prior_rel, "tick": tick},
        ))
    events.append(SimulationEvent(
        event_type="alliance_accepted", event_category="faction",
        tick=tick, entity_id=None, severity="INFO",
        source_system="event_extractor", message="",
        payload={"faction_id": fid, "partner_id": other_fid},
    ))
    return events


def _diplomatic_events(ctx: ExtractContext, upd: Any, fid: Any, _seen_diplo_pairs: set[Any]) -> list[SimulationEvent]:
    """diplomatic_transition, and the alliance events when the new state is ALLIED."""
    tick = ctx.tick
    events: list[SimulationEvent] = []
    # FACTION: diplomatic_transition (PP-10) — one event per ordered pair
    for other_fid, new_state in (upd.diplomatic_relations_set or {}).items():
        pair = frozenset({fid, other_fid})
        if pair not in _seen_diplo_pairs:
            _seen_diplo_pairs.add(pair)
            state_name = getattr(new_state, "name", str(new_state))
            events.append(SimulationEvent(
                event_type="diplomatic_transition", event_category="faction",
                tick=tick, entity_id=None, severity="INFO",
                source_system="event_extractor", message="",
                payload={
                    "faction_id": fid,
                    "target_faction_id": other_fid,
                    "new_state": state_name,
                },
            ))
            # FACTION: alliance_accepted (PP-08/10) — when new state is ALLIED
            if state_name == "ALLIED":
                events.extend(_alliance_events(ctx, fid, other_fid))
    return events


def _territory_events(ctx: ExtractContext, upd: Any, fid: Any) -> list[SimulationEvent]:
    """territory_ownership_changed and resource_seized."""
    tick = ctx.tick
    current_state = ctx.current_state
    events: list[SimulationEvent] = []
    # FACTION: territory_ownership_changed (PP-11). faction_territory_pct
    # (TCK-20260807-FACTION-TERRITORY-PCT-PAYLOAD-GAP): this faction's post-update
    # territory count over total world regions — FactionScorer's faction_monopoly/
    # faction_conquest_degenerate branches depend on this key, previously never set.
    _total_regions = len(getattr(current_state, "regions", None) or {})
    _curr_faction_st = (getattr(current_state, "factions", None) or {}).get(fid)
    _curr_territory = getattr(_curr_faction_st, "territory", None) or ()
    _territory_pct = (len(_curr_territory) / _total_regions) if _total_regions > 0 else 0.0
    for region_id in (upd.territory_add or ()):
        events.append(SimulationEvent(
            event_type="territory_ownership_changed", event_category="faction",
            tick=tick, entity_id=None, severity="WARNING",
            source_system="event_extractor", message="",
            payload={"faction_id": fid, "region_id": region_id,
                     "faction_territory_pct": _territory_pct},
        ))
        # FACTION: resource_seized — territory transfer driven by faction conflict
        if getattr(upd, "tension_delta", 0.0) > 0:
            events.append(SimulationEvent(
                event_type="resource_seized", event_category="faction",
                tick=tick, entity_id=None, severity="WARNING",
                source_system="event_extractor", message="",
                payload={"faction_id": fid, "region_id": region_id, "tick": tick},
            ))
    return events


def tension_events(prior_state: Any, upd: Any, tick: int, levels: dict[Any, float], source_system: str) -> list[SimulationEvent]:
    """faction_tension_delta; `threshold_crossed` is set only when this update lifts the faction past the level.

    `levels` carries each faction's tension across this tick's updates: one tick can hold several for one faction.
    """
    if getattr(upd, "tension_delta", 0.0) == 0.0:
        return []
    fid = upd.faction_id
    if fid not in levels:
        prior = (getattr(prior_state, "factions", None) or {}).get(fid)
        levels[fid] = prior.tension_level if prior is not None else 0.0
    before = levels[fid]
    levels[fid] = max(0.0, min(1.0, before + upd.tension_delta))
    payload = {"faction_id": fid, "delta": upd.tension_delta}
    if before <= DEFEND_BORDER_TENSION < levels[fid]:
        payload["threshold_crossed"] = True
    return [SimulationEvent(
        event_type="faction_tension_delta", event_category="faction",
        tick=tick, entity_id=None, severity="INFO",
        source_system=source_system, message="",
        payload=payload,
    )]


def faction_update_events(ctx: ExtractContext) -> list[SimulationEvent]:
    """One event set per FactionUpdate record (rollback path only)."""
    update = ctx.update
    _push_shapers_active = ctx.push_shapers_active
    events: list[SimulationEvent] = []
    # Faction events from FactionUpdate records (PP-08/09/10/11). Flag-gated
    # (TCK-20260806-PUSH-CUTOVER-COMBAT-ECONOMY-FACTION): live behind FactionShaper when
    # ENABLE_PUSH_EVENT_SHAPERS is "ON" (default); this loop is the rollback path when it
    # isn't. Every event this loop produces (diplomatic_transition, alliance_proposed,
    # alliance_accepted, territory_ownership_changed, resource_seized, faction_tension_delta)
    # is migrated — no partial-condition case here. faction_extinct (below)
    # is explicitly DEFERRED, not migrated, and stays fully unconditional.
    _seen_diplo_pairs: set = set()
    _tension_levels: dict = {}
    _faction_upds = getattr(update, "faction_updates", None)
    if not isinstance(_faction_upds, (list, tuple)) or _push_shapers_active:
        _faction_upds = ()
    for upd in _faction_upds:
        fid = upd.faction_id
        events.extend(_diplomatic_events(ctx, upd, fid, _seen_diplo_pairs))
        events.extend(_territory_events(ctx, upd, fid))
        events.extend(tension_events(ctx.prior_state, upd, ctx.tick, _tension_levels, "event_extractor"))
    return events


def _people_of_living_body(entity: Any) -> str | None:
    """The catalog faction of a body that is alive and has one, else None (a dead body, or one that belongs to no people)."""
    if getattr(getattr(entity, "combat", None), "alive", None) is not True:
        return None
    faction_id = getattr(getattr(entity, "identity", None), "properties", {}).get("faction_id")
    return faction_id if isinstance(faction_id, str) and faction_id else None


def _lost_members(prior: dict, current: dict) -> tuple[set[str], set[str]]:
    """The factions that lost a living member between the two states, and those of them that lost one to death."""
    lost: set[str] = set()
    died: set[str] = set()
    for eid, prior_ent in prior.items():
        faction_id = _people_of_living_body(prior_ent)
        if faction_id is None:
            continue
        entity = current.get(eid)
        if _people_of_living_body(entity) != faction_id:
            lost.add(faction_id)
            if entity is not None and entity.combat.alive is False:
                died.add(faction_id)
    return lost, died


def faction_extinct_events(ctx: ExtractContext) -> list[SimulationEvent]:
    """faction_extinct for each faction that lost its last living member on this tick, in faction-id order.

    Read from the two states, never from the update: a body can die in apply (hunger accrual) with no entity update, and dead bodies stay in the state. Members are counted by
    ``combat.alive`` and the catalog ``properties["faction_id"]``. The living are counted only on a tick on which some faction lost a member, so a faction with no member at the start is never reported.
    """
    current, prior = ctx.current_state.entities, ctx.prior_state.entities
    if not isinstance(current, dict) or not isinstance(prior, dict):
        return []
    lost, died = _lost_members(prior, current)
    if not lost:
        return []
    remaining = {_people_of_living_body(entity) for entity in current.values()}
    events: list[SimulationEvent] = []
    for faction_id in sorted(lost - remaining):
        payload: dict[str, Any] = {"faction_id": faction_id}
        if faction_id in died:
            payload["last_death_tick"] = ctx.tick
        events.append(SimulationEvent(
            event_type="faction_extinct", event_category="faction",
            tick=ctx.tick, entity_id=None, severity="WARNING",
            source_system="event_extractor", message="", payload=payload,
        ))
    return events
