"""The payloads of ``demographic_birth`` and ``demographic_mortality`` (TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER).

One builder for both emit paths (the live ``DeferredInstrumentationShaper`` and the rollback branch of ``extraction/lifecycle.py``), so the two cannot drift: a test pins
that they emit the same payload. A birth carries what the add's declared ``SpawnSource`` says (kind, parents, rule, corpse); a death carries the typed cause the lifecycle
resolver wrote (``LifecycleComponent.death_record``, else the passive cause), never one inferred from hp or hunger. Reads only.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

UNSOURCED = "unsourced"
UNKNOWN_CAUSE = "unknown"
UNKNOWN_RECORD_CAUSE = "UNKNOWN"  # DeathCause.UNKNOWN's value: a record with no recorded reason


def spawn_source_of(update: Any, entity_id: Any) -> Optional[Any]:
    """The ``SpawnSource`` a StateUpdate declares for the added entity, or None."""
    return (getattr(update, "entity_spawn_sources", None) or {}).get(entity_id)


def birth_payload(new_ent: Any, source: Optional[Any]) -> Dict[str, Any]:
    """``{kind, talent, traits, source, parent_ids, rule_kind, rule_id, source_corpse_id}``; ``talent`` is the rank of the new body's birth gift (None: no gift) and ``traits`` the ids of its birth traits, ``source`` is the entity's ``SpawnSource`` (None: ``unsourced``)."""
    gift = getattr(getattr(new_ent, "lifecycle", None), "birth_gift", None)
    payload: Dict[str, Any] = {"kind": getattr(new_ent, "kind", None), "talent": getattr(gift, "rank", None), "traits": list(getattr(gift, "traits", ())), "source": UNSOURCED, "parent_ids": [], "rule_kind": None, "rule_id": None, "source_corpse_id": None}
    if source is not None:
        payload["source"] = getattr(getattr(source, "kind", None), "value", UNSOURCED)
        payload["parent_ids"] = list(getattr(source, "parent_ids", ()) or ())
        payload["rule_kind"] = getattr(source, "rule_kind", None)
        payload["rule_id"] = getattr(source, "rule_id", None)
        payload["source_corpse_id"] = getattr(source, "source_corpse_id", None)
    return payload


def reportable_removal(prior_ent: Any) -> bool:
    """A removed body is a demographic mortality only if it existed and was still alive: a body that died in place was reported by ``body_died`` when it died."""
    return prior_ent is not None and getattr(getattr(prior_ent, "combat", None), "alive", None) is not False


def death_cause_name(life: Any) -> str:
    """The ONE cause spelling and precedence for a dead body, shared by the run ledger's death tally and the ``body_died`` / ``demographic_mortality`` payloads: a real passive
    cause (starvation, sleep deprivation) first, then the recorded ``death_reason``, then the typed record's cause unless it is UNKNOWN, else ``unknown``. The spelling is the
    ledger's (``STARVATION``, ``COMBAT``...): the gate's deaths-by-cause rows read it."""
    passive = getattr(getattr(life, "passive_death_cause", None), "value", None)
    if passive:
        return str(passive)
    reason = getattr(life, "death_reason", None)
    if reason:
        return str(reason)
    typed = getattr(getattr(getattr(life, "death_record", None), "cause", None), "value", None)
    if typed and typed != UNKNOWN_RECORD_CAUSE:
        return str(typed)
    return UNKNOWN_CAUSE


def mortality_payload(prior_ent: Any) -> Dict[str, Any]:
    """``{kind, cause, last_attacker_id, hazard_kind}`` of a removed entity (``cause`` is ``unknown`` when none was written)."""
    life = getattr(prior_ent, "lifecycle", None)
    record = getattr(life, "death_record", None)
    return {"kind": getattr(prior_ent, "kind", None), "cause": death_cause_name(life), "last_attacker_id": getattr(record, "last_attacker_id", None), "hazard_kind": getattr(record, "hazard_kind", None)}
