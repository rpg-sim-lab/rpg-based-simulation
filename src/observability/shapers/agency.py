"""Agency (commitment and rejection) event shaper."""
from __future__ import annotations

from typing import Any, List

from src.core.health_rule import settle_health
from src.core.state import AuthoritativeState
from src.core.strategic import ProjectState, ProjectStatus
from src.core.updates import StateUpdate
from src.domains.commitment.abandonment import (
    AbandonmentCategory,
    AbandonmentClassification,
    AbandonmentEvaluator,
)
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent
from src.observability.shapers.current_view import current_projects as _current_projects
from src.systems.strategic_systems.intelligence import _MAX_CONSECUTIVE_REJECTIONS


def _health_after_tick(prior_ent: Any, combat_upd: Any) -> tuple[int, int]:
    """(hp, max_hp) the apply step leaves this tick, from the prior body and its CombatUpdate (``health_rule``)."""
    prior_hp = getattr(getattr(prior_ent, "combat", None), "hp", 100)
    max_hp = getattr(getattr(prior_ent, "combat", None), "max_hp", 100) + getattr(combat_upd, "max_hp_delta", 0)
    return (prior_hp if combat_upd is None else settle_health(prior_hp, combat_upd, max_hp)), max_hp


def _commitment_abandoned(eid: int, project: ProjectState, classification: AbandonmentClassification, tick: int) -> SimulationEvent:
    """The event of a project that turned ABANDONED: its kind, what ended it, and the behavioural class of the end."""
    return SimulationEvent(
        event_type="commitment_abandoned", event_category="strategy",
        tick=tick, entity_id=eid, severity="INFO",
        source_system="event_shapers", message="",
        payload={
            "entity_id": eid,
            "project_id": project.id,
            "category": classification.category.value,
            "penalty": classification.penalty,
            "project_kind": getattr(project.kind, "value", project.kind),
            "ended_by": project.ended_by.value if project.ended_by is not None else None,
            "tick": tick,
        },
    )


class AgencyShaper:
    """AGENCY domain shaper — commitment_abandoned, rejection_cascade_tick
    (TCK-20260807-COMMITMENT-ABANDONED-PUSH-MIGRATION-GAP,
    TCK-20260807-REJECTION-CASCADE-TICK-PUSH-MIGRATION-GAP).

    Two source mechanisms, both confirmed against `event_extractor.py`'s existing behavior:

    1. `commitment_abandoned` — reconstructs each entity's current `projects` dict via
       `_current_projects()` (same helper `NarrativeShaper` uses) and checks the generic
       `ProjectState.status` (NOT `QuestState.quest_status` — this applies to ANY project kind,
       quest or not) for an ABANDONED transition. `hp`/`max_hp` are reconstructed from
       `prior_ent.combat` + this tick's `CombatUpdate` through `health_rule.settle_health` (falling back to the prior value
       when no combat update exists this tick) — the same prior-plus-delta reconstruction
       `CombatShaper` uses for its own `new_hp`, since this event needs the
       POST-mutation hp/max_hp (matching `event_extractor.py`'s own read of `current_state`'s
       `entity.combat.hp`), not the prior tick's value.
    2. `rejection_cascade_tick` — a pure `update`-derived population aggregate (counts rejected
       `intent_results` across all of `update.entity_updates`), no `prior_state` comparison
       needed at all — already the simplest possible shape for this architecture.

    Deliberately NOT colocated with `NarrativeShaper` despite sharing `_current_projects()`:
    `run_shadow_shapers()` gates delivery per-registry, not per-event, and
    `ENABLE_PUSH_EVENT_SHAPERS_QUEST` already defaults `ON` — colocating here would deliver these
    two events live immediately with no independent verification window, so this shaper gets its
    own dedicated `ENABLE_PUSH_EVENT_SHAPERS_AGENCY` flag/registry instead, mirroring exactly why
    `NarrativeShaper` itself needed its own flag apart from `ENABLE_PUSH_EVENT_SHAPERS_PHASE2`.
    """

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        # No volumization rule applies to either event (same confirmation as EconomyShaper/
        # FactionShaper/StrategyShaper/NarrativeShaper — neither is one of event_extractor.py's 3
        # mode-gated types). `mode` accepted for EventShaper protocol conformance only.
        events: List[SimulationEvent] = []
        entity_updates = getattr(update, "entity_updates", None) or {}

        # commitment_abandoned
        for eid, e_upd in entity_updates.items():
            prior_ent = prior_state.entities.get(eid)
            if prior_ent is None:
                continue

            strategic_upd = getattr(e_upd, "strategic", None)
            if strategic_upd is None:
                continue

            prior_projects = getattr(getattr(prior_ent, "strategic", None), "projects", None) or {}
            current_projects = _current_projects(prior_ent, strategic_upd)

            for qid, qstate in current_projects.items():
                prior_qstate = prior_projects.get(qid)
                if prior_qstate is None:
                    continue
                if not (getattr(prior_qstate, "status", None) != ProjectStatus.ABANDONED
                        and getattr(qstate, "status", None) == ProjectStatus.ABANDONED):
                    continue

                combat_upd = getattr(e_upd, "combat", None)
                hp, max_hp = _health_after_tick(prior_ent, combat_upd)

                classification = AbandonmentEvaluator.evaluate_abandonment(
                    hp, max_hp,
                    is_party_in_combat=False,   # Q1: default; see plan decisions (P1F-ABANDONMENT-TYPE)
                    is_greed_driven=False,       # Q1: default; see plan decisions
                )
                if classification.category != AbandonmentCategory.SURVIVAL:
                    events.append(_commitment_abandoned(eid, qstate, classification, tick))

        # rejection_cascade_tick — population aggregate, update-only, no prior_state needed
        total_rejections = 0
        reason_counts: dict[str, int] = {}
        for e_upd in entity_updates.values():
            for ir in (getattr(e_upd, "intent_results", None) or []):
                if not getattr(ir, "accepted", True):
                    total_rejections += 1
                    reason = getattr(ir, "reason", None) or "unknown"
                    reason_counts[reason] = reason_counts.get(reason, 0) + 1
        if total_rejections >= _MAX_CONSECUTIVE_REJECTIONS:
            dominant = max(reason_counts, key=reason_counts.__getitem__) if reason_counts else "unknown"
            events.append(SimulationEvent(
                event_type="rejection_cascade_tick", event_category="strategy",
                tick=tick, entity_id=None, severity="WARNING",
                source_system="event_shapers", message="",
                payload={
                    "count": total_rejections,
                    "tick": tick,
                    "dominant_failure_reason": dominant,
                },
            ))

        return events
