"""The events of the hits a body took in one tick (TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM).

``CombatShaper`` calls ``hit_events``; like the shapers, this reads the prior state and the tick's update only."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.core.enums import EntityRole
from src.core.health_rule import settle_health
from src.core.species import species_of
from src.core.state import AuthoritativeState
from src.observability.config import ObservabilityMode
from src.observability.events import SimulationEvent
from src.observability.extraction.combat import (
    NEAR_DEATH_THRESHOLD as _NEAR_DEATH_THRESHOLD,
)

# Real mechanics-bible modifier order (docs/mechanics/02_combat_laws.md §2), used as the
# deterministic tie-break when multiple tactical modifiers are simultaneously active on the
# same attack -- TCK-20260809-COMBAT-TACTICAL-VARIETY-SCORER-GAP-FIX. Deliberately excludes
# FINAL_ATK_MULT/FINAL_DEF_MULT (aggregate multipliers, not a discrete condition) and
# WOUND_INFLICTED (wound tracking) -- all real CombatUpdate.trace keys, none a "tactical modifier" in the mechanics-bible sense.
_TACTICAL_MODIFIER_ORDER = (
    "HIGH_GROUND", "FLANKING", "SURROUNDED", "COVER_REDUCTION",
    "SHATTER", "EXHAUSTION", "STAMINA_EXHAUSTION", "BOND_SYNERGY",
)


def _select_tactical_modifier(trace: Optional[Dict[str, Any]]) -> Optional[str]:
    """First real tactical-modifier key present in a real CombatUpdate.trace, checked in
    mechanics-bible table order -- CombatScorer's own tactical_variety signal (+1 per unique
    modifier ever seen) expects a single string per combat_damage event, not the full trace."""
    if not trace:
        return None
    for key in _TACTICAL_MODIFIER_ORDER:
        if key in trace:
            return key
    return None


def _one_decimal(value: Optional[float]) -> Optional[float]:
    """Attack and defence are shown with at most one decimal; the review record keeps the full number."""
    return None if value is None else round(value, 1)


def combat_entity_snapshot(ent: Optional[Any]) -> Optional[Dict[str, Any]]:
    """Real, honest snapshot of one combat participant's own state at the moment of a
    combat_engagement_started/ended event -- level, hp/max_hp, atk/def, role/faction/species,
    bravery, action_style -- sufficient to later judge whether a given combat scenario was
    reasonable (TCK-20260809-COMBAT-LIFECYCLE-OBSERVABILITY). Reads prior_state only, matching
    this shaper's own prior_state+update-only design. Returns None if ent is None (e.g. an
    attacker_id that no longer resolves in prior_state)."""
    if ent is None:
        return None
    identity = getattr(ent, "identity", None)
    combat = getattr(ent, "combat", None)
    role_val: Any = getattr(identity, "role", None)
    role_name: Optional[str]
    try:
        role_name = EntityRole(role_val).name
    except ValueError:
        role_name = str(role_val) if role_val is not None else None
    properties = getattr(identity, "properties", None) or {}
    personality = getattr(identity, "personality", None)
    return {
        "level": getattr(identity, "evolution_level", None),
        "hp": getattr(combat, "hp", None),
        "max_hp": getattr(combat, "max_hp", None),
        "atk": _one_decimal(getattr(combat, "atk", None)),
        "def_stat": _one_decimal(getattr(combat, "def_stat", None)),
        "role": role_name,
        "faction_id": properties.get("faction_id"),
        "species_id": species_of(ent),
        "bravery": getattr(personality, "bravery", None),
        "action_style": getattr(combat, "action_style", None),
    }


def _damage_by_attacker(combat_upd: Any, eid: int) -> Dict[int, int]:
    """The damage each attacker's blows of this tick did to body ``eid``, in the order of their first blow."""
    damage: Dict[int, int] = {}
    for blow in combat_upd.fight_blows:
        if blow.defender_id == eid:
            damage[blow.attacker_id] = damage.get(blow.attacker_id, 0) + blow.damage
    return damage


def _damage_events(combat_upd: Any, eid: int, damage_by_attacker: Dict[int, int], is_lethal: bool, tick: int) -> List[SimulationEvent]:
    """One ``combat_damage`` row per attacker. The merged update keeps one attacker (the last hit's) and its trace, so that attacker's row carries the tactical modifier."""
    modifier_row = combat_upd.attacker_id if combat_upd.attacker_id in damage_by_attacker else next(reversed(damage_by_attacker))
    tactical_modifier = _select_tactical_modifier(combat_upd.trace)
    events: List[SimulationEvent] = []
    for hitter_id, damage in damage_by_attacker.items():
        payload: Dict[str, Any] = {"attacker_id": hitter_id, "damage": int(damage), "is_lethal": is_lethal}
        if tactical_modifier is not None and hitter_id == modifier_row:
            payload["tactical_modifier"] = tactical_modifier
        events.append(SimulationEvent(
            event_type="combat_damage", event_category="combat", tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="", payload=payload,
        ))
    return events


def hit_events(prior_state: AuthoritativeState, eid: int, combat_upd: Any, tick: int, mode: ObservabilityMode) -> List[SimulationEvent]:
    """The events of the hits one body took this tick, read from the tick's ``FightBlow`` records, so neither a heal nor the land's drain of the same tick hides a hit.

    ``combat_damage`` is one row per attacker; the other events state something about the body and are one each. The health shown is ``health_rule``'s, against the max
    hp the apply step uses. ``is_lethal`` says the hits alone took the last health."""
    damage_by_attacker = _damage_by_attacker(combat_upd, eid)
    if not damage_by_attacker:
        return []

    prior_ent = prior_state.entities[eid]
    prior_hp = prior_ent.combat.hp
    prior_max_hp = prior_ent.combat.max_hp
    new_hp = settle_health(prior_hp, combat_upd, prior_max_hp + combat_upd.max_hp_delta)
    alive = combat_upd.alive_set if combat_upd.alive_set is not None else prior_ent.combat.alive
    is_lethal = sum(damage_by_attacker.values()) >= prior_hp
    attacker_id = combat_upd.attacker_id

    events: List[SimulationEvent] = []
    # Volumization rule (matches event_extractor.py exactly): skip routine, non-lethal damage in LIGHT/LONG_RUN mode.
    if is_lethal or mode not in (ObservabilityMode.LIGHT, ObservabilityMode.LONG_RUN):
        events.extend(_damage_events(combat_upd, eid, damage_by_attacker, is_lethal, tick))
    if prior_hp == prior_max_hp:
        events.append(SimulationEvent(
            event_type="combat_initiated", event_category="combat", tick=tick, entity_id=eid, severity="INFO",
            source_system="event_shapers", message="", payload={"attacker_id": attacker_id},
        ))
        # trigger_reason: a legal attack that is not an opportunity attack only comes from tactical.py's own ATTACK/SKILL emission branch.
        events.append(SimulationEvent(
            event_type="combat_engagement_started", event_category="combat", tick=tick, entity_id=eid, target_id=attacker_id,
            severity="INFO", source_system="event_shapers", message="",
            payload={
                "trigger_reason": "OPPORTUNITY_ATTACK" if combat_upd.is_opportunity_attack else "GOAL_ENGAGE",
                "defender_snapshot": combat_entity_snapshot(prior_ent),
                "attacker_snapshot": combat_entity_snapshot(prior_state.entities.get(attacker_id)),
            },
        ))
    # An opportunity attack only fires on a hostile's own disengagement movement (movement.py), so this is "caught while fleeing"; a kill has its own outcome.
    if combat_upd.is_opportunity_attack and combat_upd.outcome_kind != "KILL":
        events.append(SimulationEvent(
            event_type="combat_engagement_ended", event_category="combat", tick=tick, entity_id=eid, target_id=attacker_id,
            severity="INFO", source_system="event_shapers", message="",
            payload={
                "outcome": "CAUGHT_FLEEING",
                "defender_snapshot": combat_entity_snapshot(prior_ent),
                "attacker_snapshot": combat_entity_snapshot(prior_state.entities.get(attacker_id)),
            },
        ))
    if new_hp < prior_max_hp * _NEAR_DEATH_THRESHOLD <= prior_hp and alive:
        events.append(SimulationEvent(
            event_type="near_death_survival", event_category="combat", tick=tick, entity_id=eid, severity="WARNING",
            source_system="event_shapers", message="", payload={"hp": new_hp, "max_hp": prior_max_hp},
        ))
    return events
