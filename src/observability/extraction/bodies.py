"""One pass over every body in the state: ``body_died`` on the alive-to-dead transition, the hunger events and the body-state events (TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER).

The per-entity extractor visits only the ids in ``update.entity_updates``, and a body whose hunger rose by passive accrual (apply.py) has none; a body that dies in place
(``alive=False`` plus a ``death_record``, no removal) is also reached only if it has an update. This pass reads every body's prior and current state, the way the run ledger
does (``RunLedger._count_deaths``), so each death and each line crossing is seen once. ``body_died`` is scored by the SURVIVAL pillar for need and hazard causes only;
``demographic_mortality`` stays the scored event of an ``entities_remove`` removal. Reads only.
"""
from __future__ import annotations

from typing import Any

from src.ai.goals.kind_group import kind_group
from src.observability.events import SimulationEvent
from src.observability.extraction.body_states import body_state_events
from src.observability.extraction.context import ExtractContext
from src.observability.extraction.hunger import hunger_events
from src.observability.lifecycle_payloads import death_cause_name

_SOURCE = "event_extractor"


def died_event(ctx: ExtractContext, eid: int, entity: Any, prior_ent: Any) -> list[SimulationEvent]:
    """One ``body_died`` when the body was alive and now is not (never for a body that was already dead or that appears dead)."""
    prior_combat, combat = getattr(prior_ent, "combat", None), getattr(entity, "combat", None)
    if prior_combat is None or combat is None or prior_combat.alive is not True or combat.alive is not False:
        return []
    life = entity.lifecycle
    record = getattr(life, "death_record", None)
    payload = {"kind": entity.kind, "kind_group": kind_group(entity), "cause": death_cause_name(life),
               "last_attacker_id": getattr(record, "last_attacker_id", None), "hazard_kind": getattr(record, "hazard_kind", None)}
    return [SimulationEvent(event_type="body_died", event_category="lifecycle", tick=ctx.tick, entity_id=eid, severity="INFO", source_system=_SOURCE, message="", payload=payload)]


def body_events(ctx: ExtractContext) -> list[SimulationEvent]:
    """Deaths, hunger events and body-state changes of every body in the current state, in entity-id order (a state that is not a plain id-to-body mapping, as in a test stand-in, yields nothing)."""
    current, prior = ctx.current_state.entities, ctx.prior_state.entities
    if not isinstance(current, dict) or not isinstance(prior, dict):
        return []
    events: list[SimulationEvent] = []
    for eid in sorted(current):
        entity, prior_ent = current[eid], prior.get(eid)
        if prior_ent is not None:
            events.extend(died_event(ctx, eid, entity, prior_ent))
        events.extend(hunger_events(ctx, eid, entity, prior_ent))
        events.extend(body_state_events(ctx, eid, entity, prior_ent))
    return events
