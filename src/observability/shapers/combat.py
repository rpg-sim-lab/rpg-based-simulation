"""Combat event shaper."""
from __future__ import annotations

import time
from typing import List, Mapping

from src.content.skills import skill_of_record
from src.core.action_record import ActionClearReason, SwingEnd, TargetSort
from src.core.species import occupation_of
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent
from src.observability.extraction.combat import (
    real_combat_update as _real_combat_update,
)
from src.observability.hit_events import (
    combat_entity_snapshot as _combat_entity_snapshot,
)
from src.observability.hit_events import hit_events

#: A swing cleared before its last tick by its striker's body giving out.
_BROKEN_BY = {ActionClearReason.DIED: SwingEnd.STRIKER_DEAD, ActionClearReason.COLLAPSED: SwingEnd.STRIKER_COLLAPSED}


def _swing_lost_events(prior_state: AuthoritativeState, entity_updates: Mapping[int, EntityUpdate], tick: int) -> List[SimulationEvent]:
    """``swing_lost`` for each swing this tick's update ends without a hit, with its reason. A swing that landed tells nothing, also when its striker dies later in the tick.
    A lost swing changes no combat record of anybody, so it is read from the action update alone."""
    events: List[SimulationEvent] = []
    for eid, e_upd in entity_updates.items():
        change, striker = e_upd.action, prior_state.entities.get(eid)
        record = None if striker is None else striker.action
        if change is None or not change.clear or record is None or record.target.sort is not TargetSort.BODY:
            continue
        end = change.swing_end
        if end is None and change.clear_reason is not None:
            end = _BROKEN_BY.get(change.clear_reason)
        if end is None or end is SwingEnd.LANDED:
            continue
        skill_id = skill_of_record(record.what)
        events.append(SimulationEvent(
            event_type="swing_lost", event_category="combat",
            tick=tick, entity_id=eid, target_id=record.target.number, severity="INFO",
            source_system="event_shapers", message="",
            payload={"reason": end.value, **({"skill_id": skill_id} if skill_id else {})},
        ))
    return events


class CombatShaper:
    """COMBAT domain shaper — combat_initiated, combat_damage, near_death_survival,
    entity_killed, plus the colocated hazard_drain_applied/hero_death_unrecorded (see
    investigation.md Decision 1 for why these two ride along).

    Reuses event_extractor._real_combat_update() as the single source of truth for the
    attacker_id-primary / outcome_kind-defense-in-depth combat-classification discriminant —
    see TCK-20260806-SIMQ-EXTRACTOR-HAZARD-COMBAT-MISCLASSIFICATION-FIX (INFRA-323) for why a
    plain outcome_kind allow-list is unsafe (collides with biological.py's SURVIVE default).

    Deliberately excluded (see investigation.md Decisions 2-3, not silently dropped):
    - demographic_mortality (despawn branch) — broader than combat, deferred to a later phase.
    - combat_resolved / attrition_threshold_crossed — dead code, never emitted by any path in
      this repo; nothing exists to migrate.
    """

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        events: List[SimulationEvent] = []
        now = time.time()
        entity_updates = getattr(update, "entity_updates", None) or {}

        for eid, e_upd in entity_updates.items():
            prior_ent = prior_state.entities.get(eid)
            if prior_ent is None:
                continue

            combat_upd = getattr(e_upd, "combat", None)

            # combat_engagement_ended(PURSUIT_ABANDONED) / (ESCAPED) -- real, but neither one
            # sets e_upd.combat (giving up a chase and a clean disengagement both involve no
            # CombatUpdate at all), so both must be checked BEFORE the combat_upd-is-None guard
            # below -- otherwise they would be silently skipped, exactly the kind of gap this
            # ticket exists to close (TCK-20260809-COMBAT-LIFECYCLE-OBSERVABILITY).
            task_upd = getattr(e_upd, "task", None)
            task_reason = None
            if task_upd is not None:
                payload_set = getattr(task_upd, "payload_set", None) or {}
                task_reason = payload_set.get("reason")
            if task_reason in ("LEASH_RETURN", "STALEMATE_BREAK"):
                prior_task = getattr(prior_ent, "task", None)
                prior_target_id = None
                if prior_task is not None:
                    prior_target_id = getattr(prior_task, "payload", None) or {}
                    prior_target_id = prior_target_id.get("target_id")
                events.append(SimulationEvent(
                    event_type="combat_engagement_ended", event_category="combat",
                    tick=tick, entity_id=eid, target_id=prior_target_id, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={
                        "outcome": "PURSUIT_ABANDONED",
                        "reason": task_reason,
                        "actor_snapshot": _combat_entity_snapshot(prior_ent),
                    },
                ))

            property_updates = getattr(e_upd, "property_updates", None) or {}
            if escape := property_updates.get("combat_escape"):
                evaded_ids = list(escape["fled"])
                events.append(SimulationEvent(
                    event_type="combat_engagement_ended", event_category="combat",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={
                        "outcome": "ESCAPED",
                        "evaded_ids": evaded_ids,
                        "actor_snapshot": _combat_entity_snapshot(prior_ent),
                    },
                ))
                # combat_resolved -- real, ready COMBAT-pillar scorer signal (+3, the largest
                # positive weight in the pillar) that has never had a real producer anywhere in
                # this repo (TCK-20260809-COMBAT-RESOLVED-SCORER-GAP-FIX). ESCAPED is a literal
                # match for the pillar contract's own wording ("clear winner, loser retreats or
                # dies") -- the loser cleanly disengaged. CombatScorer requires no specific
                # payload fields, only a matching event_type.
                events.append(SimulationEvent(
                    event_type="combat_resolved", event_category="combat",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"outcome": "ESCAPED"},
                ))

            if combat_upd is None:
                continue

            events.extend(hit_events(prior_state, eid, combat_upd, tick, mode))
            real_combat = _real_combat_update(e_upd)

            # entity_killed — gated on outcome_kind=="KILL" specifically (matches
            # LifecycleSystem.resolve_lifecycle()'s own real trigger for lifecycle.active's
            # combat-caused transition), NOT alive_set/HP arithmetic. Two disclosed, narrower-than-
            # old-extractor gaps, both confirmed by direct pipeline tracing during this ticket's
            # shadow-comparison investigation (see investigation.md's Reopen Notes):
            # (1) old-age deaths (LifecycleSystem's other trigger) never carry a combat_upd at all
            #     — genuinely outside this shaper's scope (COMBAT domain, not lifecycle/aging).
            # (2) hazard-caused "death" (combat.alive=False via alive_set) can transition
            #     lifecycle.active on a LATER tick than the causing CombatUpdate, with no
            #     combat_upd present at the tick the transition itself becomes visible — confirmed
            #     empirically (hero_guild_routing_seed42: combat.alive flips at tick 4, lifecycle
            #     .active flips at tick 5, zero entity_updates present at tick 5). The
            #     "prior_state+update alone" design cannot see a transition with no update record
            #     to read. Both gaps are the SAME underlying limitation — no update-record signal
            #     exists at the tick a non-KILL-tagged lifecycle transition becomes visible — not
            #     two separate bugs. The old extractor's kill-events branch fires on ANY
            #     lifecycle.active transition regardless of cause or timing; this shaper covers
            #     only same-tick, outcome_kind=="KILL" combat deaths. Real-corpus frequency of gap
            #     (2) specifically must be quantified by this ticket before cutover — see
            #     Recommendation.
            if getattr(combat_upd, "outcome_kind", None) == "KILL":
                killer_id = real_combat.attacker_id if real_combat is not None else None
                events.append(SimulationEvent(
                    event_type="entity_killed", event_category="combat",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"killer_id": killer_id},
                ))
                killer_ent = prior_state.entities.get(killer_id) if killer_id is not None else None
                events.append(SimulationEvent(
                    event_type="combat_engagement_ended", event_category="combat",
                    tick=tick, entity_id=eid, target_id=killer_id, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={
                        "outcome": "KILL",
                        "defender_snapshot": _combat_entity_snapshot(prior_ent),
                        "attacker_snapshot": _combat_entity_snapshot(killer_ent),
                    },
                ))
                # combat_resolved -- real, ready COMBAT-pillar scorer signal (+3, the largest
                # positive weight in the pillar) that has never had a real producer anywhere in
                # this repo (TCK-20260809-COMBAT-RESOLVED-SCORER-GAP-FIX). KILL is a literal
                # match for the pillar contract's own wording ("clear winner, loser retreats or
                # dies") -- the loser died. CombatScorer requires no specific payload fields,
                # only a matching event_type.
                events.append(SimulationEvent(
                    event_type="combat_resolved", event_category="combat",
                    tick=tick, entity_id=eid, target_id=killer_id, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"outcome": "KILL"},
                ))
                if occupation_of(prior_ent) == "hero":
                    events.append(SimulationEvent(
                        event_type="hero_death_unrecorded", event_category="lifecycle",
                        tick=tick, entity_id=eid, severity="WARNING",
                        source_system="event_shapers", message="",
                        payload={"entity_id": eid},
                    ))

            # hazard_drain_applied — colocated per Decision 1, not COMBAT-scored but same
            # typed-record read as everything above.
            # Keyed on the independent `hazard_damage` signal, not outcome_kind, so it also fires for
            # an entity combat already resolved this tick (outcome_kind kept as KILL/DEFEAT/...).
            hazard_damage = getattr(combat_upd, "hazard_damage", 0)
            if isinstance(hazard_damage, int) and hazard_damage > 0:
                events.append(SimulationEvent(
                    event_type="hazard_drain_applied", event_category="combat",
                    tick=tick, entity_id=eid, severity="WARNING",
                    source_system="event_shapers", message="",
                    payload={"damage": int(hazard_damage)},
                ))

        return events + _swing_lost_events(prior_state, entity_updates, tick)
