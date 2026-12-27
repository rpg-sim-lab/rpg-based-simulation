"""Strategy, cognition and information event shaper."""
from __future__ import annotations

from typing import List

from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.divergence_episode import DivergenceEpisodes, against_top_danger
from src.observability.events import SimulationEvent
from src.observability.extraction.leads import BELIEF_STALE_TICKS as _BELIEF_STALE_TICKS
from src.observability.extraction.leads import CERTAINTY_FLOAT as _CERTAINTY_FLOAT
from src.observability.extraction.strategy import cognition_update_events, search_events
from src.observability.shapers.current_view import current_leads as _current_leads


class StrategyShaper:
    """AGENCY/COGNITION/INFORMATION (+ colocated SOCIAL `cooperation_event`) domain shaper —
    route_selected, action_executed, route_family_first_use, defer_with_reason,
    self_model_updated, search_started, search_ended, belief_assimilated, belief_updated, route_new_query, cooperation_event,
    lead_certainty_changed, lead_certainty_updated, belief_stale, decision_diverged_by_belief,
    decision_divergence_detected.

    Two source mechanisms, both confirmed against `event_extractor.py:295-563`'s existing
    behavior (see agent-working/stored_artifacts/TCK-20260806-PUSH-SHAPER-REGISTRY-STRATEGY/investigation.md):

    1. `EntityUpdate.property_updates` (a generic per-tick key/value bag) and
       `EntityUpdate.self_model_bundle_set` — read directly for `route_selected`/
       `action_executed`/`route_family_first_use`/`defer_with_reason`/`self_model_updated`/
       `belief_assimilated`/`belief_updated`/`route_new_query`/`cooperation_event`. These were
       already effectively push-shaped in the old extractor (zero prior/current diffing involved
       there either) — just relocated here.
    2. Reconstructed "current view" via `_current_leads()` (leads) and direct
       `StrategicUpdate.current_project_id_set`/`concerns_add_or_update` reads (falling back to
       `prior_ent.strategic` when a field wasn't set this tick — the same fallback pattern
       `CombatShaper` already uses for `alive_set`) — for `lead_certainty_changed`/
       `lead_certainty_updated`/`belief_stale`/`decision_diverged_by_belief`/
       `decision_divergence_detected`, which the old extractor implements by diffing fully
       materialized post-apply state. Confirmed this reconstruction is sufficient (not merely
       approximate) because `dirty_entity_ids` in `event_extractor.py:122` is ALSO
       `update.entity_updates.keys()` under normal operation — the old extractor only visits
       entities with some update this tick too, the same precondition this shaper's own
       `entity_updates.items()` loop already requires. `belief_stale` specifically needs the FULL
       current lead set re-checked every visited tick (a lead can go stale from pure time passing,
       with no lead-specific change that tick) — `_current_leads()` provides that, not just the
       delta list, which is why it's a shared module-level helper rather than inlined.
    """

    # Per-run tracking, NOT durable state — mirrors EventExtractor's identically-named class
    # attributes exactly (same "once per entity per run" / "once per lead per run" semantics for
    # route_family_first_use/belief_stale). Must be cleared at run start via reset_run_state(),
    # same as EventExtractor's own cache — found missing during this ticket's own real-kernel
    # verification (a fresh StrategyShaper cache would otherwise leak across separate runs within
    # the same process, e.g. two consecutive calibration runs in one pytest session).
    _seen_routing_families: dict = {}
    _emitted_stale_leads: set = set()

    @classmethod
    def reset_run_state(cls) -> None:
        """Clear transient per-run state. Call at run start (Kernel.__init__, alongside
        EventExtractor.reset_run_state()) and in test teardown."""
        cls._seen_routing_families.clear()
        cls._emitted_stale_leads.clear()

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        # No volumization rule applies to any of this shaper's events (same confirmation as
        # EconomyShaper/FactionShaper — none of these appear in event_extractor.py's 3 mode
        # checks). `mode` accepted for EventShaper protocol conformance only.
        events: List[SimulationEvent] = []
        entity_updates = getattr(update, "entity_updates", None) or {}

        for eid, e_upd in entity_updates.items():
            prior_ent = prior_state.entities.get(eid)
            if prior_ent is None:
                continue

            prop = getattr(e_upd, "property_updates", None) or {}

            # AGENCY: route_selected / action_executed / route_family_first_use
            routing_family = prop.get("last_routing_family")
            if routing_family:
                events.append(SimulationEvent(
                    event_type="route_selected", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"family": routing_family},
                ))
                events.append(SimulationEvent(
                    event_type="action_executed", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"family": routing_family},
                ))
                seen = StrategyShaper._seen_routing_families.setdefault(eid, set())
                if routing_family not in seen:
                    seen.add(routing_family)
                    events.append(SimulationEvent(
                        event_type="route_family_first_use", event_category="strategy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"entity_id": eid, "family": routing_family, "tick": tick},
                    ))

            # AGENCY: defer_with_reason
            defer_reason = prop.get("last_defer_reason")
            if defer_reason:
                events.append(SimulationEvent(
                    event_type="defer_with_reason", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"entity_id": eid, "reason": defer_reason, "tick": tick},
                ))

            events.extend(cognition_update_events(eid, e_upd, tick))  # COGNITION: blocker_removed, self_model_updated

            # INFORMATION: belief_assimilated + belief_updated
            if prop.get("last_assimilated_tick") == prior_state.tick:
                subject = prop.get("last_assimilated_subject", "unknown")
                events.append(SimulationEvent(
                    event_type="belief_assimilated", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"subject": subject},
                ))
                events.append(SimulationEvent(
                    event_type="belief_updated", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"subject": subject},
                ))

            # INFORMATION: route_new_query
            if prop.get("last_routed_query_tick") == prior_state.tick:
                subject = prop.get("last_routed_query_subject", "unknown")
                events.append(SimulationEvent(
                    event_type="route_new_query", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"subject": subject},
                ))

            # SOCIAL: cooperation_event (colocated here, not SocialShaper — same
            # property_updates-reading code region as the events above)
            if prop.get("last_cooperation_decision") is not None:
                events.append(SimulationEvent(
                    event_type="cooperation_event", event_category="social",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"entity_id": eid, "decision": str(prop["last_cooperation_decision"])},
                ))

            # --- Reconstructed-current-view events (leads/projects/concerns) ---
            strategic_upd = getattr(e_upd, "strategic", None)
            if strategic_upd is None:
                continue
            prior_strategic = getattr(prior_ent, "strategic", None)
            if prior_strategic is None:
                continue

            events.extend(search_events(eid, getattr(prior_strategic, "projects", None) or {}, strategic_upd, tick))  # COGNITION: search_started, search_ended

            prior_leads = getattr(prior_strategic, "leads", None) or {}
            current_leads = _current_leads(prior_ent, strategic_upd)

            new_project_id = getattr(strategic_upd, "current_project_id_set", None)
            curr_proj_id = new_project_id if new_project_id is not None else getattr(prior_strategic, "current_project_id", None)

            # Cognition: lead_certainty_changed / Information: lead_certainty_updated —
            # only leads genuinely touched this tick (leads_add_or_update), matching the old
            # extractor's own "lead.certainty != prior_lead.certainty" gate exactly.
            for lead in (getattr(strategic_upd, "leads_add_or_update", None) or []):
                prior_lead = prior_leads.get(lead.id)
                if prior_lead is not None and lead.certainty != prior_lead.certainty:
                    events.append(SimulationEvent(
                        event_type="lead_certainty_changed", event_category="strategy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={
                            "lead_id": lead.id,
                            "from_certainty": str(prior_lead.certainty),
                            "to_certainty": str(lead.certainty),
                        },
                    ))
                    _prior_cv = _CERTAINTY_FLOAT.get(getattr(prior_lead.certainty, "value", str(prior_lead.certainty)), 0.0)
                    _curr_cv = _CERTAINTY_FLOAT.get(getattr(lead.certainty, "value", str(lead.certainty)), 0.0)
                    events.append(SimulationEvent(
                        event_type="lead_certainty_updated", event_category="strategy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={
                            "lead_id": lead.id,
                            "certainty_delta": round(_curr_cv - _prior_cv, 4),
                            "lead_active": curr_proj_id is not None,
                        },
                    ))

            # Information: belief_stale — re-checks EVERY current lead (not just ones touched
            # this tick), matching the old extractor's own full-scan behavior exactly (both are
            # gated on the entity having some update this tick, per the class docstring).
            for lead in current_leads.values():
                cert_str = getattr(lead.certainty, "value", str(lead.certainty))
                age = tick - int(getattr(lead, "discovered_tick", tick))
                stale_key = (eid, lead.id)
                if (stale_key not in StrategyShaper._emitted_stale_leads
                        and cert_str in ("VAGUE", "EXHAUSTED")
                        and age > _BELIEF_STALE_TICKS):
                    StrategyShaper._emitted_stale_leads.add(stale_key)
                    events.append(SimulationEvent(
                        event_type="belief_stale", event_category="strategy",
                        tick=tick, entity_id=eid, severity="INFO",
                        source_system="event_shapers", message="",
                        payload={"lead_id": lead.id, "certainty": cert_str},
                    ))

            # Information: decision_diverged_by_belief — pursuing a non-information project while
            # holding a VAGUE/EXHAUSTED lead.
            current_projects = dict(getattr(prior_strategic, "projects", None) or {})
            for proj in (getattr(strategic_upd, "projects_add_or_update", None) or []):
                current_projects[proj.id] = proj
            for pid in (getattr(strategic_upd, "projects_remove", None) or ()):
                current_projects.pop(pid, None)

            proj_kind = DivergenceEpisodes.project_kind(curr_proj_id, current_projects, current_leads)
            if DivergenceEpisodes.started(eid, proj_kind):
                events.append(SimulationEvent(
                    event_type="decision_diverged_by_belief", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"project_kind": proj_kind},
                ))

            # Cognition: decision_divergence_detected — the entity keeps a non-survival project while
            # its top-urgency concern is a DANGER above 0.7; once per episode (DivergenceEpisodes).
            current_concerns = dict(getattr(prior_strategic, "concerns", None) or {})
            for concern in (getattr(strategic_upd, "concerns_add_or_update", None) or []):
                current_concerns[concern.id] = concern
            for cid in (getattr(strategic_upd, "concerns_remove", None) or ()):
                current_concerns.pop(cid, None)

            against = against_top_danger(curr_proj_id, current_projects, current_concerns)
            started = DivergenceEpisodes.against_danger_started(eid, against is not None)  # runs on every tick: a None ends the episode
            if started and against is not None:  # started implies against is not None; the None test narrows the type
                events.append(SimulationEvent(
                    event_type="decision_divergence_detected", event_category="strategy",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload=against,
                ))

        return events
