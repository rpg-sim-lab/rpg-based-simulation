"""Meals and hunger stages as events (TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER).

``biological_state_changed`` fires on a change in the vitals path, which is off in LIGHT and LONG_RUN and which no pillar reads; a body that eats leaves no event of its own.
These three events are emitted in every mode SimQ runs in, from the same prior and current entity the extractor already holds: ``meal_eaten`` (the shared ``is_meal`` rule,
the one the gate's V9 counter uses), and ``hunger_weakened_entered`` / ``hunger_starving_entered`` on the tick hunger rises through the weakened or the starving line.
The lines come from ``src.core.need_lines`` (one source); the meal threshold from the watch settings of the run (none loaded: no events, never a guess). Reads only.
"""
from __future__ import annotations

from typing import Any

from src.ai.goals.kind_group import kind_group
from src.core.need_lines import STARVING_LINE, WEAKENED_LINE
from src.observability.events import SimulationEvent
from src.observability.extraction.context import ExtractContext
from src.observability.starvation_watch import EAT_SOURCES, current_watch, is_meal

_SOURCE = "event_extractor"


def _hunger_pair(entity: Any, prior_ent: Any) -> Any:
    """``(before, now)`` hunger of a living body with real numbers (``before`` None for a body that just appeared), or None for a stand-in, a dead body or no settings."""
    combat = getattr(entity, "combat", None)
    if current_watch() is None or combat is None or combat.alive is not True:
        return None  # no settings, a stand-in without a body, or a dead body
    now = entity.biological.hunger
    before = prior_ent.biological.hunger if prior_ent is not None else None  # a body that just appeared has no prior: it enters from below
    numbers = (now,) if before is None else (now, before)
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in numbers):
        return None  # the vitals extractor's rule: only real numbers (a stand-in object in a test is not a body)
    return before, now


def hunger_events(ctx: ExtractContext, eid: int, entity: Any, prior_ent: Any) -> list[SimulationEvent]:
    """``meal_eaten`` and the two hunger-stage events of one living body (``prior_ent`` None: it just appeared, so it enters each line it is at or above), or nothing when the run has no watch settings."""
    pair = _hunger_pair(entity, prior_ent)
    if pair is None:
        return []
    before, now = pair
    watch = current_watch()
    if watch is None:
        return []
    events: list[SimulationEvent] = []
    upd = (getattr(ctx.update, "entity_updates", None) or {}).get(eid)
    results = getattr(upd, "intent_results", None) or []
    if before is not None and is_meal(before, now, results, watch.meal_min_drop):
        eaten_through = sorted({getattr(r, "source_kind", "") for r in results if getattr(r, "accepted", False) and getattr(r, "source_kind", "") in EAT_SOURCES})
        events.append(_event("meal_eaten", ctx, eid, "INFO", {"kind_group": kind_group(entity), "hunger_before": before, "hunger_after": now, "drop": before - now, "sources": eaten_through}))
    group = kind_group(entity)
    if (before is None or before < WEAKENED_LINE) and now >= WEAKENED_LINE:
        events.append(_event("hunger_weakened_entered", ctx, eid, "WARNING", {"kind_group": group, "hunger": now, "hp": entity.combat.hp}))
    if (before is None or before < STARVING_LINE) and now >= STARVING_LINE:
        events.append(_event("hunger_starving_entered", ctx, eid, "WARNING", {"kind_group": group, "hunger": now, "hp": entity.combat.hp}))
    return events


def _event(event_type: str, ctx: ExtractContext, eid: int, severity: Any, payload: dict) -> SimulationEvent:
    return SimulationEvent(event_type=event_type, event_category="lifecycle", tick=ctx.tick, entity_id=eid, severity=severity, source_system=_SOURCE, message="", payload=payload)
