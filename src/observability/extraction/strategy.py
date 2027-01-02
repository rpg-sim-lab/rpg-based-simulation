"""Agency and strategy events of one entity, and the population-level rejection cascade."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Optional

from src.content.perception_settings import perception_settings
from src.core.cognition import PLACE_ID_PREFIX, known_place, known_places_of
from src.core.strategic import (
    ErrandAct,
    GoalKind,
    ObjectiveStatus,
    ProjectEnd,
    ProjectStatus,
    is_live_project,
)
from src.observability.events import SimulationEvent
from src.observability.extraction.context import ExtractContext


def route_events(ctx: ExtractContext, eid: int, e_upd_ext: Any) -> list[SimulationEvent]:
    """route_selected, action_executed, route_family_first_use and defer_with_reason (rollback path only)."""
    run_state = ctx.run_state
    tick = ctx.tick
    _push_shapers_phase2_active = ctx.push_shapers_phase2_active
    events: list[SimulationEvent] = []
    prop = getattr(e_upd_ext, "property_updates", None) or {}
    if not _push_shapers_phase2_active:
        # Agency: route_selected / action_executed
        routing_family = prop.get("last_routing_family")
        if routing_family:
            events.append(SimulationEvent(
                event_type="route_selected", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_extractor", message="",
                payload={"family": routing_family},
            ))
            events.append(SimulationEvent(
                event_type="action_executed", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_extractor", message="",
                payload={"family": routing_family},
            ))
            # Agency: route_family_first_use (once per novel family per entity per run)
            seen = run_state._seen_routing_families.setdefault(eid, set())
            if routing_family not in seen:
                seen.add(routing_family)
                events.append(SimulationEvent(
                    event_type="route_family_first_use", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_extractor", message="",
                    payload={"entity_id": eid, "family": routing_family, "tick": tick},
                ))

        # Agency: defer_with_reason — property set by phase.py on DEFER_WITH_REASON
        # path. Key "last_defer_reason" must match phase.py property_updates key
        # exactly.
        defer_reason = prop.get("last_defer_reason")
        if defer_reason:
            events.append(SimulationEvent(
                event_type="defer_with_reason", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_extractor", message="",
                payload={"entity_id": eid, "reason": defer_reason, "tick": tick},
            ))
    return events


def belief_events(ctx: ExtractContext, eid: int, e_upd_ext: Any) -> list[SimulationEvent]:
    """self_model_updated, belief_assimilated, belief_updated, route_new_query and cooperation_event (rollback path only)."""
    tick = ctx.tick
    prior_state = ctx.prior_state
    _push_shapers_phase2_active = ctx.push_shapers_phase2_active
    events: list[SimulationEvent] = []
    prop = getattr(e_upd_ext, "property_updates", None) or {}
    if not _push_shapers_phase2_active:
        # Cognition: self_model_updated (PP-03)
        if getattr(e_upd_ext, "self_model_bundle_set", None) is not None:
            events.append(SimulationEvent(
                event_type="self_model_updated", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_extractor", message="",
                payload={},
            ))

        # Information: belief_assimilated + belief_updated (PP-04)
        if prop.get("last_assimilated_tick") == prior_state.tick:
            subject = prop.get("last_assimilated_subject", "unknown")
            events.append(SimulationEvent(
                event_type="belief_assimilated", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_extractor", message="",
                payload={"subject": subject},
            ))
            events.append(SimulationEvent(
                event_type="belief_updated", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_extractor", message="",
                payload={"subject": subject},
            ))

        # Information: route_new_query (fix 4,
        # TCK-20260712-SIMQ-INFORMATION-ROUTING-CLOSURE)
        if prop.get("last_routed_query_tick") == prior_state.tick:
            subject = prop.get("last_routed_query_subject", "unknown")
            events.append(SimulationEvent(
                event_type="route_new_query", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_extractor", message="",
                payload={"subject": subject},
            ))

        # Social: cooperation_event (PP-05)
        if prop.get("last_cooperation_decision") is not None:
            events.append(SimulationEvent(
                event_type="cooperation_event", event_category="social",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_extractor", message="",
                payload={"entity_id": eid,
                         "decision": str(prop["last_cooperation_decision"])},
            ))
    return events


def cognition_update_events(eid: int, e_upd: Any, tick: int, prior_ent: Any = None, prior_state: Any = None) -> list[SimulationEvent]:
    """The COGNITION events one entity update carries, in this order: blocker_removed (divergence 2.214),
    one per blocker removed with a typed reason (``blockers_removed_for``, ordered by blocker id; the reason
    lives on the event only, never in state), then self_model_updated when the update sets a self-model bundle, then the search events, the errand events, the hunt events, the told-fact events and the unserved visits."""
    removed = getattr(getattr(e_upd, "strategic", None), "blockers_removed_for", None) or {}
    events = [
        SimulationEvent(
            event_type="blocker_removed", event_category="strategy",
            tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="",
            payload={"entity_id": eid, "blocker_id": blocker_id, "reason": getattr(removal, "value", str(removal)), "tick": tick},
        )
        for blocker_id, removal in sorted(removed.items())
    ]
    if getattr(e_upd, "self_model_bundle_set", None) is not None:
        events.append(SimulationEvent(
            event_type="self_model_updated", event_category="strategy",
            tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="",
            payload={},
        ))
    events.extend(_search_events(eid, prior_ent, getattr(e_upd, "strategic", None), tick))
    events.extend(_gear_errand_events(eid, prior_ent, getattr(e_upd, "strategic", None), tick))
    events.extend(_strength_errand_events(eid, prior_ent, getattr(e_upd, "strategic", None), tick))
    events.extend(_hunt_events(eid, prior_ent, getattr(e_upd, "strategic", None), prior_state, tick))
    events.extend(_fact_events(eid, prior_ent, getattr(e_upd, "cognition_bundle_set", None), tick))
    events.extend(_unserved_visit_events(eid, prior_ent, e_upd, prior_state, tick))
    events.extend(_left_land_events(eid, prior_ent, getattr(e_upd, "strategic", None), tick))
    return events


def _left_land_events(eid: int, prior_ent: Any, strategic_upd: Any, tick: int) -> list[SimulationEvent]:
    """left_harmful_land, once, when a walk off harmful land is completed: the land under the body takes nothing. A walk that is superseded, given up or removed says
    nothing. Compared from the records; nothing is stored."""
    return [
        SimulationEvent(
            event_type="left_harmful_land", event_category="strategy",
            tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="",
            payload={"entity_id": eid, "project_id": pid, "tick": tick},
        )
        for pid, project, now, _prior in _errand_turns(prior_ent, strategic_upd, GoalKind.LEAVE_LAND)
        if not now and project is not None and project.status == ProjectStatus.COMPLETED
    ]


#: The typed ends of a visit that the place could not serve.
_UNSERVED_ENDS = (ProjectEnd.REFUSED, ProjectEnd.WAY_CLOSED, ProjectEnd.CROWDED_OUT)


def _visited_building(project: Any, prior_state: Any) -> Optional[int]:
    """The id of the building the project's active objective walks to, or None. A resource node id wins over a building id, as the resolver reads a target."""
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    try:
        target = int(objective.target) if objective is not None else None
    except (TypeError, ValueError):
        return None
    if target is None or target in prior_state.resource_nodes or target not in prior_state.buildings:
        return None
    return target


def _refused_there(cognition: Any, place_id: str, tick: int) -> list[str]:
    """The services the remembered place refused that are still inside the recheck time; empty for a place that is not remembered."""
    after: Any = SimpleNamespace(cognition=cognition)
    place = known_place(after, place_id)
    if place is None:
        return []
    window = perception_settings().place_recheck_ticks
    return sorted(refusal.purpose.value for refusal in place.refusals if 0 <= tick - refusal.tick < window)


def _unserved_visit_events(eid: int, prior_ent: Any, e_upd: Any, prior_state: Any, tick: int) -> list[SimulationEvent]:
    """visit_ended_unserved, once, when a project that walks to a building ends refused, with its way closed or left for its crowd. Compared from the records; nothing is stored."""
    strategic = getattr(e_upd, "strategic", None)
    if prior_ent is None or prior_state is None or strategic is None:
        return []
    events: list[SimulationEvent] = []
    for project in getattr(strategic, "projects_add_or_update", None) or []:
        prior = prior_ent.strategic.projects.get(project.id)
        if project.ended_by not in _UNSERVED_ENDS or (prior is not None and prior.ended_by is not None):
            continue
        building = _visited_building(project, prior_state)
        if building is None:
            continue
        place_id = f"building:{building}"
        cognition = getattr(e_upd, "cognition_bundle_set", None) or prior_ent.cognition  # the refusal may be written in this same tick
        events.append(SimulationEvent(
            event_type="visit_ended_unserved", event_category="strategy",
            tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="",
            payload={"entity_id": eid, "place_id": place_id, "need": project.kind.value, "ended_by": project.ended_by.value,
                     "refused": _refused_there(cognition, place_id, tick), "tick": tick},
        ))
    return events


#: How a search's typed end reads; any other end, and none, is "given_up".
_SEARCH_ENDS: dict[object, str] = {ProjectEnd.ARRIVED: "found", ProjectEnd.TIME_SPENT: "exhausted", ProjectEnd.PLACE_GONE: "exhausted"}


def _before_and_after(prior_ent: Any, strategic_upd: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """The projects before the tick, and those the update writes (None for a removed one), by id."""
    after: dict[str, Any] = {p.id: p for p in (getattr(strategic_upd, "projects_add_or_update", None) or [])}
    after.update(dict.fromkeys(getattr(strategic_upd, "projects_remove", None) or ()))
    return getattr(getattr(prior_ent, "strategic", None), "projects", None) or {}, after


def _searching(project: Any) -> bool:
    return project is not None and is_live_project(project) and any(o.errand_act == ErrandAct.EXPLORE.value for o in project.objectives)


def _search_events(eid: int, prior_ent: Any, strategic_upd: Any, tick: int) -> list[SimulationEvent]:
    """search_started and search_ended, only when a walk over unseen cells becomes live or stops being live (a suspended one is live). Compared from the records; nothing is stored."""
    prior_projects, after = _before_and_after(prior_ent, strategic_upd)
    events: list[SimulationEvent] = []
    for pid, project in after.items():
        was, now = _searching(prior_projects.get(pid)), _searching(project)
        if was == now:
            continue
        payload = {"entity_id": eid, "project_id": pid, "tick": tick}
        if now:  # two literal calls: the emitted-event scan reads the names
            events.append(SimulationEvent(
                event_type="search_started", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="", payload=payload,
            ))
            continue
        end = getattr(project, "ended_by", None)
        events.append(SimulationEvent(
            event_type="search_ended", event_category="strategy",
            tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="",
            payload={**payload, "reason": _SEARCH_ENDS.get(end, "given_up"), "ended_by": getattr(end, "value", None)},
        ))
    return events


#: How an errand's typed end reads; any other end, and none, is "given_up".
_ERRAND_ENDS: dict[object, str] = {ProjectEnd.ARRIVED: "arrived", ProjectEnd.DEATH: "died"}


def _errand_act(project: Any) -> Optional[str]:
    """What the errand set out to do at its place."""
    return next((o.errand_act for o in getattr(project, "objectives", ()) if o.errand_act), None)


def _errand_turns(prior_ent: Any, strategic_upd: Any, goal: GoalKind) -> list[tuple[str, Any, bool, Any]]:
    """(project id, record after or None, now live, record before) for each project of ``goal`` that becomes live or stops being live. Compared from the records; nothing is stored."""
    prior_projects, after = _before_and_after(prior_ent, strategic_upd)

    def live(project: Any) -> bool:
        return project is not None and is_live_project(project) and getattr(project.kind, "value", project.kind) == goal.value

    return [(pid, project, live(project), prior_projects.get(pid)) for pid, project in after.items() if live(prior_projects.get(pid)) != live(project)]


def _end_payload(project: Any, prior: Any) -> dict[str, Any]:
    end = getattr(project, "ended_by", None)
    return {"reason": _ERRAND_ENDS.get(end, "given_up"), "act": _errand_act(project or prior), "ended_by": getattr(end, "value", None)}


def _gear_errand_events(eid: int, prior_ent: Any, strategic_upd: Any, tick: int) -> list[SimulationEvent]:
    """gear_errand_started and gear_errand_ended, only when an errand for better gear becomes live or stops being live.
    What was bought, and for how much, is on the tick's ``shop_transaction``; what it replaced is on ``item_equipped`` when the body puts it on."""
    events: list[SimulationEvent] = []
    for pid, project, now, prior in _errand_turns(prior_ent, strategic_upd, GoalKind.GEAR):
        payload = {"entity_id": eid, "project_id": pid, "tick": tick}
        if now:  # two literal calls: the emitted-event scan reads the names
            events.append(SimulationEvent(
                event_type="gear_errand_started", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="", payload=payload,
            ))
            continue
        events.append(SimulationEvent(
            event_type="gear_errand_ended", event_category="strategy",
            tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="",
            payload={**payload, **_end_payload(project, prior)},
        ))
    return events


def _strength_errand_events(eid: int, prior_ent: Any, strategic_upd: Any, tick: int) -> list[SimulationEvent]:
    """strength_errand_started and strength_errand_ended, only when an errand for getting stronger (now: a lesson) becomes live or stops being live.
    An ``arrived`` end is a lesson taken."""
    events: list[SimulationEvent] = []
    for pid, project, now, prior in _errand_turns(prior_ent, strategic_upd, GoalKind.STRENGTH):
        payload = {"entity_id": eid, "project_id": pid, "tick": tick}
        if now:  # two literal calls: the emitted-event scan reads the names
            events.append(SimulationEvent(
                event_type="strength_errand_started", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="", payload=payload,
            ))
            continue
        events.append(SimulationEvent(
            event_type="strength_errand_ended", event_category="strategy",
            tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="",
            payload={**payload, **_end_payload(project, prior)},
        ))
    return events


def _quarry_of(project: Any) -> Optional[int]:
    """The body a live hunger project goes after, or None: of its steps only a hunt names a body."""
    if project is None or not is_live_project(project) or getattr(project.kind, "value", project.kind) != GoalKind.HUNGER.value:
        return None
    return next((o.target_entity_id for o in project.objectives if o.id == project.active_objective_id), None)


def _hunt_end(project: Any, quarry: int, next_quarry: Optional[int]) -> str:
    if next_quarry is not None:
        return "switched"
    if getattr(project, "ended_by", None) is ProjectEnd.DEATH:
        return "died"
    resolved = any(o.target_entity_id == quarry and o.status is ObjectiveStatus.RESOLVED for o in getattr(project, "objectives", ()))
    return "prey_dead" if resolved else "given_up"


def _tiles_between(hunter: Any, quarry: Any) -> Optional[int]:
    """Steps between the tiles the two stand on; None when one is missing."""
    if hunter is None or quarry is None:
        return None
    (hx, hy), (qx, qy) = hunter.navigation.position, quarry.navigation.position
    return abs(int(hx) - int(qx)) + abs(int(hy) - int(qy))


def _hunt_events(eid: int, prior_ent: Any, strategic_upd: Any, prior_state: Any, tick: int) -> list[SimulationEvent]:
    """hunt_started and hunt_ended, only when the body a hunger project goes after changes; a switch is the end of one hunt and the start of the next.
    ``distance`` is the tiles between the two before the tick, None when the quarry is not in that state. Compared from the records; nothing is stored."""
    prior_projects, after = _before_and_after(prior_ent, strategic_upd)
    bodies = getattr(prior_state, "entities", None) or {}
    events: list[SimulationEvent] = []
    for pid, project in after.items():
        was, now = _quarry_of(prior_projects.get(pid)), _quarry_of(project)
        if was == now:
            continue
        payload = {"entity_id": eid, "project_id": pid, "tick": tick}
        if was is not None:  # two literal calls: the emitted-event scan reads the names
            events.append(SimulationEvent(
                event_type="hunt_ended", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="",
                payload={**payload, "quarry_id": was, "reason": _hunt_end(project, was, now)},
            ))
        if now is not None:
            events.append(SimulationEvent(
                event_type="hunt_started", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="", payload={**payload, "quarry_id": now, "distance": _tiles_between(prior_ent, bodies.get(now))},
            ))
    return events


def _fact_events(eid: int, prior_ent: Any, cognition: Any, tick: int) -> list[SimulationEvent]:
    """fact_told (on the teller) and fact_taken (on the hearer), once for each place the hearer was told of and did not remember before this tick. Compared from the records; nothing is stored."""
    if prior_ent is None or cognition is None:
        return []
    after: Any = SimpleNamespace(cognition=cognition)
    events: list[SimulationEvent] = []
    for place_class in PLACE_ID_PREFIX:
        for place in known_places_of(after, place_class, accept=lambda p: p.told is not None):
            if place.told is None or known_place(prior_ent, place.place_id) is not None:
                continue
            teller = place.told.source_id
            payload = {"teller_id": teller, "hearer_id": eid, "fact": "place", "place_id": place.place_id, "tick": tick}
            events.append(SimulationEvent(  # two literal calls: the emitted-event scan reads the names
                event_type="fact_told", event_category="strategy",
                tick=tick, entity_id=teller, severity="INFO",
                source_system="event_shapers", message="", payload={"entity_id": teller, **payload},
            ))
            events.append(SimulationEvent(
                event_type="fact_taken", event_category="strategy",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="", payload={"entity_id": eid, **payload},
            ))
    return events


def _rejection_tally(ctx: ExtractContext) -> tuple[int, dict[str, int]]:
    """The number of rejected intent results this tick and a count per reason."""
    update = ctx.update
    _total_rejections = 0
    _reason_counts: dict[str, int] = {}
    _all_upd = getattr(update, "entity_updates", {}) or {}
    for _e_upd in _all_upd.values():
        for _ir in (getattr(_e_upd, "intent_results", None) or []):
            if not getattr(_ir, "accepted", True):
                _total_rejections += 1
                _r = getattr(_ir, "reason", None) or "unknown"
                _reason_counts[_r] = _reason_counts.get(_r, 0) + 1
    return _total_rejections, _reason_counts


def rejection_cascade_events(ctx: ExtractContext) -> list[SimulationEvent]:
    """rejection_cascade_tick, a population aggregate computed after the entity loop (rollback path only)."""
    tick = ctx.tick
    _push_shapers_agency_active = ctx.push_shapers_agency_active
    events: list[SimulationEvent] = []
    # Agency: rejection_cascade_tick — post-entity-loop population aggregate. Flag-gated
    # (TCK-20260807-REJECTION-CASCADE-TICK-PUSH-MIGRATION-GAP): live behind AgencyShaper when
    # ENABLE_PUSH_EVENT_SHAPERS_AGENCY is "ON" (default); the block below is the rollback path.
    if not _push_shapers_agency_active:
        _total_rejections, _reason_counts = _rejection_tally(ctx)
        if _total_rejections >= ctx.max_consecutive_rejections:
            _dominant = max(_reason_counts, key=_reason_counts.__getitem__) if _reason_counts else "unknown"
            events.append(SimulationEvent(
                event_type="rejection_cascade_tick", event_category="strategy",
                tick=tick, entity_id=None, severity="WARNING",
                source_system="event_extractor", message="",
                payload={
                    "count": _total_rejections,
                    "tick": tick,
                    "dominant_failure_reason": _dominant,
                },
            ))
    return events
