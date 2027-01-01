"""Progression event shaper."""
from __future__ import annotations

import dataclasses
from typing import Any, Dict, List

from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent
from src.observability.extraction.progression import (
    XP_PLATEAU_TICKS as _XP_PLATEAU_TICKS,
)


def _only_fight_bookkeeping(e_upd: Any) -> bool:
    """The update carries nothing but fight-record bookkeeping (routed blows, a record's end): it makes no body eligible for a progression event
    (rpg-planner B2: the fight record causes nothing beyond its XP, which arrives as an identity update of its own)."""
    if not isinstance(e_upd, EntityUpdate) or not e_upd.has_fight_bookkeeping():
        return False  # a test double or a non-entity update carries no fight bookkeeping
    return dataclasses.replace(e_upd, fight_blows=(), fight_record_clear=False, learned_set=()).is_noop()


def _level_growth_payload(id_upd: Any) -> Dict[str, Any]:
    """The points a level-up granted by attribute (totals of ``levels_gained`` levels, before aptitude), the bravery read and the reasons, for the level_up event; empty when the update carries none."""
    growth = getattr(id_upd, "level_growth", None)
    if growth is None:
        return {}
    reasons = [{"reason": named.reason.value, "attribute": named.attribute} for named in growth.reasons]
    return {**dict(growth.points), "levels_gained": growth.levels_gained, "bravery": growth.bravery, "reasons": reasons}


class ProgressionShaper:
    """PROGRESSION domain shaper — xp_granted, level_up, entity_evolved, skill_unlocked,
    trait_expressed, pillar_trait_unlocked, progression_conversion_applied,
    progression_plateau_detected.

    Confirmed against `event_extractor.py:266-282,773-834` and `src/core/updates.py:220-243`
    (`IdentityUpdate`): every event except `progression_plateau_detected` reads an already-typed
    delta field directly — `evolution_points_delta`/`evolution_level_set`/`learned_skills`
    (confirmed a per-tick accumulator, not a full-snapshot replacement, by tracing its
    construction site: `src/engine/evolution.py:122-125`'s
    `learned_skills=list(set(id_upd.learned_skills + skills_to_learn))` unions newly-unlocked
    skill IDs into whatever the update already carries)/`traits_add`/`breakthroughs_add`/
    `unspent_ap_delta`. `progression_plateau_detected` is cross-tick derived (XP unchanged for
    `_XP_PLATEAU_TICKS`, or level>=5 with zero skills) — same shaper-local per-run state pattern
    `StrategyShaper` already established for `belief_stale`/`route_family_first_use`, not new
    instrumentation.
    """

    # Per-run tracking, NOT durable state — mirrors EventExtractor's identically-named class
    # attributes. Must be cleared via reset_run_state(), same as StrategyShaper's own caches.
    _last_xp_tick: dict = {}
    _emitted_plateau: set = set()

    @classmethod
    def reset_run_state(cls) -> None:
        """Clear transient per-run state. Call at run start (Kernel.__init__) and in test
        teardown."""
        cls._last_xp_tick.clear()
        cls._emitted_plateau.clear()

    def shape(
        self,
        prior_state: AuthoritativeState,
        update: StateUpdate,
        tick: int,
        mode: ObservabilityMode = ObservabilityMode.LIGHT,
    ) -> List[SimulationEvent]:
        # No volumization rule applies to any of PROGRESSION's events (none appear in
        # event_extractor.py's 3 mode checks). `mode` accepted for protocol conformance only.
        events: List[SimulationEvent] = []
        entity_updates = getattr(update, "entity_updates", None) or {}

        for eid, e_upd in entity_updates.items():
            prior_ent = prior_state.entities.get(eid)
            prior_id = self._eligible_identity(prior_ent, e_upd)
            if prior_id is None:
                continue
            # id_upd may be None — an entity can have SOME update this tick (e.g. a routing
            # change) without an identity-specific one. Only the direct-field events below need a
            # real id_upd to read from; progression_plateau_detected must still run using
            # prior_id alone (matching event_extractor.py's own dirty_entity_ids gate, which is
            # "any update this tick", not "an identity update specifically" — the SAME gap found
            # and fixed for belief_stale in StrategyShaper, confirmed here via a real kernel run
            # showing zero shaper-sourced progression_plateau_detected events despite the old
            # extractor firing 32 times on an identical run).
            id_upd = getattr(e_upd, "identity", None)
            if id_upd is not None:
                events.extend(self._xp_and_level_events(eid, tick, prior_id, id_upd))
                events.extend(self._unlock_events(eid, tick, id_upd))
            events.extend(self._evolution_events(eid, tick, prior_ent, e_upd))
            events.extend(self._plateau_events(eid, tick, prior_id, id_upd))

        return events

    def _eligible_identity(self, prior_ent: Any, e_upd: Any) -> Any:
        """The prior identity of a body that may emit progression events, else None."""
        if prior_ent is None or _only_fight_bookkeeping(e_upd):
            return None
        return getattr(prior_ent, "identity", None)

    def _xp_and_level_events(
        self, eid: int, tick: int, prior_id: Any, id_upd: Any
    ) -> List[SimulationEvent]:
        events: List[SimulationEvent] = []
        # xp_granted / level_up
        xp_delta = getattr(id_upd, "evolution_points_delta", 0)
        if xp_delta > 0:
            events.append(SimulationEvent(
                event_type="xp_granted", event_category="lifecycle",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="",
                payload={"amount": xp_delta},
            ))

        new_level = getattr(id_upd, "evolution_level_set", None)
        if new_level is not None and new_level > getattr(prior_id, "evolution_level", 1):
            events.append(SimulationEvent(
                event_type="level_up", event_category="lifecycle",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="",
                payload={"new_level": new_level, **_level_growth_payload(id_upd)},
            ))
        return events

    def _unlock_events(
        self, eid: int, tick: int, id_upd: Any
    ) -> List[SimulationEvent]:
        events: List[SimulationEvent] = []
        # skill_unlocked / trait_expressed / pillar_trait_unlocked — each field is a
        # per-tick accumulator of newly-unlocked IDs, not a full snapshot (class docstring).
        sources = dict(getattr(id_upd, "skill_sources", None) or ())
        for sk in sorted(getattr(id_upd, "learned_skills", None) or [], key=lambda _id: _id):
            events.append(SimulationEvent(
                event_type="skill_unlocked", event_category="lifecycle",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="",
                payload={"skill_id": sk, "tick": tick, "source": sources.get(sk)},
            ))
        for tr in sorted(getattr(id_upd, "traits_add", None) or [], key=lambda _id: _id):
            events.append(SimulationEvent(
                event_type="trait_expressed", event_category="lifecycle",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="",
                payload={"trait_id": tr, "tick": tick},
            ))
        for bt in sorted(getattr(id_upd, "breakthroughs_add", None) or [], key=lambda _id: _id):
            events.append(SimulationEvent(
                event_type="pillar_trait_unlocked", event_category="lifecycle",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="",
                payload={"trait_id": bt, "tick": tick},
            ))

        # progression_conversion_applied — unspent_ap decreased (AP converted to a stat)
        ap_delta = getattr(id_upd, "unspent_ap_delta", 0)
        if ap_delta < 0:
            events.append(SimulationEvent(
                event_type="progression_conversion_applied", event_category="lifecycle",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="",
                payload={"ap_spent": -ap_delta, "tick": tick},
            ))
        return events

    def _evolution_events(
        self, eid: int, tick: int, prior_ent: Any, e_upd: Any
    ) -> List[SimulationEvent]:
        events: List[SimulationEvent] = []
        # entity_evolved (TCK-20260906-ENTITY-EVOLVED-EVENT-GAP): species evolution at level
        # thresholds (src/engine/evolution.py's EvolutionSystem). Unlike xp_granted/level_up
        # above, `kind_set` lives directly on EntityUpdate (e_upd), not IdentityUpdate
        # (id_upd). No entity writer of `kind_set` exists in src (M1: kind is the species and never changes in a run), so this branch stays quiet; it still
        # diffs against prior_ent.kind, not just a non-None value.
        new_kind = getattr(e_upd, "kind_set", None)
        if new_kind is not None and new_kind != prior_ent.kind:
            events.append(SimulationEvent(
                event_type="entity_evolved", event_category="lifecycle",
                tick=tick, entity_id=eid, severity="INFO",
                source_system="event_shapers", message="",
                payload={"previous_kind": prior_ent.kind, "new_kind": new_kind},
            ))
        return events

    def _plateau_events(
        self, eid: int, tick: int, prior_id: Any, id_upd: Any
    ) -> List[SimulationEvent]:
        events: List[SimulationEvent] = []
        xp_delta = getattr(id_upd, "evolution_points_delta", 0) if id_upd is not None else 0
        new_level = getattr(id_upd, "evolution_level_set", None) if id_upd is not None else None
        # progression_plateau_detected — cross-tick derived, shaper-local state. Runs for any
        # entity with SOME update this tick (see note above), not just an identity update.
        curr_xp = getattr(prior_id, "evolution_points", 0) + xp_delta
        prior_xp = getattr(prior_id, "evolution_points", 0)
        if curr_xp != prior_xp:
            ProgressionShaper._last_xp_tick[eid] = tick
        elif eid not in ProgressionShaper._emitted_plateau:
            since = tick - ProgressionShaper._last_xp_tick.get(eid, 0)
            curr_level = new_level if new_level is not None else getattr(prior_id, "evolution_level", 1)
            curr_skills = set(getattr(prior_id, "learned_skills", None) or set()) | set(
                getattr(id_upd, "learned_skills", None) or [])
            if since > _XP_PLATEAU_TICKS:
                ProgressionShaper._emitted_plateau.add(eid)
                events.append(SimulationEvent(
                    event_type="progression_plateau_detected", event_category="lifecycle",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"type": "xp_rate_zero", "ticks_since_xp": since},
                ))
            elif curr_level >= 5 and not curr_skills:
                ProgressionShaper._emitted_plateau.add(eid)
                events.append(SimulationEvent(
                    event_type="progression_plateau_detected", event_category="lifecycle",
                    tick=tick, entity_id=eid, severity="INFO",
                    source_system="event_shapers", message="",
                    payload={"type": "skill_silence", "level": curr_level},
                ))
        return events
