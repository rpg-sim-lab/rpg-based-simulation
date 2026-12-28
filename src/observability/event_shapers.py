"""Apply-layer (push-based) event shapers — TCK-20260806-PUSH-SHAPER-REGISTRY-COMBAT,
TCK-20260806-PUSH-SHAPER-ECONOMY-FACTION.

Alternative to EventExtractor's post-tick snapshot-diff model: shapers here derive events
directly from `prior_state` + `update` (the typed, already-causally-tagged records domain systems
produce), the same two objects already available before ApplyPath.apply_generation() ever runs.
No post-mutation `current_state` is read. See
agent-working/stored_artifacts/TCK-20260806-SIMQ-OBSERVABILITY-PUSH-MIGRATION-EPIC/investigation.md's "Design
refinement" section for the full reasoning.

SHADOW mode only in this ticket: shapers construct events, but nothing here delivers them to the
live BoundedObservabilityQueue. That is TCK-20260806-PUSH-CUTOVER-COMBAT-ECONOMY-FACTION's job,
gated on TCK-20260806-PUSH-SHADOW-VALIDATION-PERF's go verdict.
"""
from __future__ import annotations

import logging
from typing import List, Protocol

from src.core.state import AuthoritativeState
from src.core.updates import StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.entity_kind_constants import SPAWN_CADENCE_EXCLUDED_OCCUPATIONS
from src.observability.events import SimulationEvent
from src.observability.hit_events import (
    combat_entity_snapshot as _combat_entity_snapshot,
)
from src.observability.shapers.agency import AgencyShaper
from src.observability.shapers.combat import CombatShaper
from src.observability.shapers.deferred_instrumentation import (
    DeferredInstrumentationShaper,
)
from src.observability.shapers.economy import EconomyShaper
from src.observability.shapers.faction import FactionShaper
from src.observability.shapers.narrative import NarrativeShaper
from src.observability.shapers.progression import ProgressionShaper
from src.observability.shapers.social import SocialShaper
from src.observability.shapers.strategy import StrategyShaper
from src.observability.shapers.world_dynamics import WorldDynamicsShaper

logger = logging.getLogger(__name__)

__all__ = [
    "AGENCY_SHAPER_REGISTRY",
    "AgencyShaper",
    "CombatShaper",
    "DeferredInstrumentationShaper",
    "EconomyShaper",
    "EventShaper",
    "FactionShaper",
    "NarrativeShaper",
    "PHASE2_SHAPER_REGISTRY",
    "ProgressionShaper",
    "QUEST_SHAPER_REGISTRY",
    "SHAPER_REGISTRY",
    "SPAWN_CADENCE_EXCLUDED_OCCUPATIONS",
    "SocialShaper",
    "StrategyShaper",
    "WorldDynamicsShaper",
    "_combat_entity_snapshot",
    "run_shadow_shapers",
]


class EventShaper(Protocol):
    """A shaper derives events for one domain from prior_state + update alone."""

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]: ...


SHAPER_REGISTRY: dict[str, list[EventShaper]] = {
    "combat": [CombatShaper()],
    "economy": [EconomyShaper()],
    "faction": [FactionShaper()],
}


QUEST_SHAPER_REGISTRY: dict[str, list[EventShaper]] = {
    "narrative": [NarrativeShaper()],
}


AGENCY_SHAPER_REGISTRY: dict[str, list[EventShaper]] = {
    "agency": [AgencyShaper()],
}


# Phase 2 domains (TCK-20260806-SIMQ-OBSERVABILITY-PUSH-MIGRATION-PHASE2-EPIC), gated by their
# own ENABLE_PUSH_EVENT_SHAPERS_PHASE2 flag inside run_shadow_shapers() itself, NOT folded into
# SHAPER_REGISTRY above. Default was "OFF" during Phase 2's build (SHADOW-validated across
# children 2-7); flipped to "ON" by TCK-20260806-PUSH-CUTOVER-PHASE2 — this is now the live
# default path for Phase 2's ~50 events, same exception class as ENABLE_PUSH_EVENT_SHAPERS.
# ENABLE_PUSH_EVENT_SHAPERS already defaults ON (Phase 1's cutover) and kernel.py's own ON/SHADOW
# switch applies uniformly to this whole module's return value — a Phase 2 shaper added directly
# to SHAPER_REGISTRY would have gone live immediately with no SHADOW window during Phase 2's own
# build, since event_extractor.py's branches for these new domains weren't flag-gated at that
# point either. Confirmed as a real bug (self_model_updated/cooperation_event double-firing) via a
# real kernel run before this separate flag/registry split was added — see
# agent-working/stored_artifacts/TCK-20260806-PUSH-SHAPER-REGISTRY-STRATEGY/investigation.md.
PHASE2_SHAPER_REGISTRY: dict[str, list[EventShaper]] = {
    "strategy": [StrategyShaper()],
    "progression": [ProgressionShaper()],
    "world_dynamics": [WorldDynamicsShaper()],
    "social": [SocialShaper()],
    "deferred_instrumentation": [DeferredInstrumentationShaper()],
}


_CONSERVATION_ECONOMY_TYPES = frozenset((
    "resource_harvested", "item_crafted", "shop_transaction",
    "paid_information_transaction", "gold_sink_fired",
))


def run_shadow_shapers(
    prior_state: AuthoritativeState,
    update: StateUpdate,
    tick: int,
    mode: ObservabilityMode = ObservabilityMode.LIGHT,
) -> List[SimulationEvent]:
    """Run every registered Phase 1 shaper (SHAPER_REGISTRY, live-delivered whenever
    ENABLE_PUSH_EVENT_SHAPERS is not OFF, per Kernel._phase_observability's own switch) plus any
    Phase 2 shaper whose own ENABLE_PUSH_EVENT_SHAPERS_PHASE2 flag is "ON" or "SHADOW".

    Phase 2 shapers are gated INSIDE this function, not by the caller: when
    ENABLE_PUSH_EVENT_SHAPERS_PHASE2="SHADOW", their events are constructed (for real-corpus
    validation) but excluded from the returned list, so Kernel._phase_observability's own
    Phase-1-flag-driven delivery decision never sees them — this is what keeps a Phase 2 shaper
    genuinely undelivered even though the Phase 1 flag it shares this function with already
    defaults ON. Default OFF: Phase 2 shapers are not constructed at all, zero overhead.

    Also computes `conservation_law_verified` (a cross-shaper aggregation, not a single domain's
    job — event_extractor.py's own version checks its own already-constructed `events` list for
    the tick; this function does the equivalent, checking the Phase 1 shapers' combined output
    computed just above) as part of the Phase 2 block, subject to the same ON/SHADOW gating as
    every other Phase 2 event.
    """
    events: List[SimulationEvent] = []
    for domain, shapers in SHAPER_REGISTRY.items():
        for shaper in shapers:
            events.extend(shaper.shape(prior_state, update, tick, mode))

    # Default "ON" (TCK-20260806-PUSH-CUTOVER-PHASE2 — was "OFF" pre-cutover, matching
    # ENABLE_PUSH_EVENT_SHAPERS's own default flip in Phase 1). Must stay in lockstep with
    # event_extractor.py's own `_push_shapers_phase2_active` default read — a mismatch between the
    # two (this defaulting OFF while the extractor's own guard defaults to suppressed) would
    # blackout every Phase 2 event with no explicit override, found and fixed during this ticket's
    # own real-kernel verification.
    phase2_mode = (getattr(prior_state, "feature_flags", None) or {}).get(
        "ENABLE_PUSH_EVENT_SHAPERS_PHASE2", "ON")
    if phase2_mode in ("ON", "SHADOW"):
        phase2_events: List[SimulationEvent] = []
        for domain, shapers in PHASE2_SHAPER_REGISTRY.items():
            for shaper in shapers:
                phase2_events.extend(shaper.shape(prior_state, update, tick, mode))

        # conservation_law_verified — throttled (1 per 50 ticks), fires when an economy
        # transaction occurred this tick (checked against `events`, the Phase 1 shapers'
        # combined output computed above, mirroring event_extractor.py's own "check
        # already-constructed events" pattern).
        if tick % 50 == 0 and any(e.event_type in _CONSERVATION_ECONOMY_TYPES for e in events):
            phase2_events.append(SimulationEvent(
                event_type="conservation_law_verified", event_category="economy",
                tick=tick, entity_id=None, severity="INFO",
                source_system="event_shapers", message="",
                payload={"tick": tick},
            ))

        if phase2_mode == "ON":
            events.extend(phase2_events)
        else:
            logger.debug(
                "push_event_shapers_phase2 SHADOW: %d events constructed (tick=%d, not delivered)",
                len(phase2_events), tick,
            )

    # Quest domain (TCK-20260807-QUEST-EVENT-PUSH-MIGRATION), gated by its OWN
    # ENABLE_PUSH_EVENT_SHAPERS_QUEST flag -- NOT folded into ENABLE_PUSH_EVENT_SHAPERS_PHASE2,
    # which already defaults "ON": reusing it would deliver this shaper live immediately with no
    # SHADOW window, the exact double-fire-risk mistake TCK-20260806-PUSH-SHAPER-REGISTRY-
    # STRATEGY already found and fixed once for Phase 2 itself (see PHASE2_SHAPER_REGISTRY's own
    # comment above). Default "ON": verified via real-kernel checks (both SHADOW-construct-only
    # and ON-deliver correctness, no double-fire against event_extractor.py's own rollback path)
    # during this same ticket, so an unconfigured run gets the new default behavior directly,
    # matching Phase 1/Phase 2's own "verify then default ON" precedent.
    quest_mode = (getattr(prior_state, "feature_flags", None) or {}).get(
        "ENABLE_PUSH_EVENT_SHAPERS_QUEST", "ON")
    if quest_mode in ("ON", "SHADOW"):
        quest_events: List[SimulationEvent] = []
        for domain, shapers in QUEST_SHAPER_REGISTRY.items():
            for shaper in shapers:
                quest_events.extend(shaper.shape(prior_state, update, tick, mode))

        if quest_mode == "ON":
            events.extend(quest_events)
        else:
            logger.debug(
                "push_event_shapers_quest SHADOW: %d events constructed (tick=%d, not delivered)",
                len(quest_events), tick,
            )

    # Agency domain (TCK-20260807-COMMITMENT-ABANDONED-PUSH-MIGRATION-GAP,
    # TCK-20260807-REJECTION-CASCADE-TICK-PUSH-MIGRATION-GAP), gated by its OWN
    # ENABLE_PUSH_EVENT_SHAPERS_AGENCY flag -- same reasoning as the Quest block above: not
    # folded into any already-ON flag, own dedicated SHADOW-validation window. Default "ON":
    # verified via real-kernel checks (both SHADOW-construct-only and ON-deliver correctness, no
    # double-fire against event_extractor.py's own rollback path) during this same ticket.
    agency_mode = (getattr(prior_state, "feature_flags", None) or {}).get(
        "ENABLE_PUSH_EVENT_SHAPERS_AGENCY", "ON")
    if agency_mode in ("ON", "SHADOW"):
        agency_events: List[SimulationEvent] = []
        for domain, shapers in AGENCY_SHAPER_REGISTRY.items():
            for shaper in shapers:
                agency_events.extend(shaper.shape(prior_state, update, tick, mode))

        if agency_mode == "ON":
            events.extend(agency_events)
        else:
            logger.debug(
                "push_event_shapers_agency SHADOW: %d events constructed (tick=%d, not delivered)",
                len(agency_events), tick,
            )

    return events
