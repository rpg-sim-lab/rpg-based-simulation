"""The payloads of ``demographic_birth`` and ``demographic_mortality`` (TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER).

One builder for both emit paths (the live ``DeferredInstrumentationShaper`` and the rollback branch of ``extraction/lifecycle.py``), so the two cannot drift: a test pins
that they emit the same payload. A birth carries what the add's declared ``SpawnSource`` says (kind, parents, rule, corpse); a death carries the typed cause the lifecycle
resolver wrote (``LifecycleComponent.death_record``, else the passive cause), never one inferred from hp or hunger. Reads only.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

UNSOURCED = "unsourced"
UNKNOWN_CAUSE = "unknown"


def spawn_source_of(update: Any, entity_id: Any) -> Optional[Any]:
    """The ``SpawnSource`` a StateUpdate declares for the added entity, or None."""
    return (getattr(update, "entity_spawn_sources", None) or {}).get(entity_id)


def birth_payload(new_ent: Any, source: Optional[Any]) -> Dict[str, Any]:
    """``{kind, source, parent_ids, rule_kind, rule_id, source_corpse_id}``; ``source`` is the entity's ``SpawnSource`` (None: ``unsourced``)."""
    payload: Dict[str, Any] = {"kind": getattr(new_ent, "kind", None), "source": UNSOURCED, "parent_ids": [], "rule_kind": None, "rule_id": None, "source_corpse_id": None}
    if source is not None:
        payload["source"] = getattr(getattr(source, "kind", None), "value", UNSOURCED)
        payload["parent_ids"] = list(getattr(source, "parent_ids", ()) or ())
        payload["rule_kind"] = getattr(source, "rule_kind", None)
        payload["rule_id"] = getattr(source, "rule_id", None)
        payload["source_corpse_id"] = getattr(source, "source_corpse_id", None)
    return payload


def mortality_payload(prior_ent: Any) -> Dict[str, Any]:
    """``{kind, cause, last_attacker_id, hazard_kind}`` from the removed entity's typed death record (``cause`` is ``unknown`` when none was written)."""
    life = getattr(prior_ent, "lifecycle", None)
    record = getattr(life, "death_record", None)
    cause = getattr(getattr(record, "cause", None), "value", None) or getattr(getattr(life, "passive_death_cause", None), "value", None) or UNKNOWN_CAUSE
    return {"kind": getattr(prior_ent, "kind", None), "cause": cause, "last_attacker_id": getattr(record, "last_attacker_id", None), "hazard_kind": getattr(record, "hazard_kind", None)}
