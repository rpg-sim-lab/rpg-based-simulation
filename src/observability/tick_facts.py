"""Facts of one tick read from the two states and the update, shared by the run ledger and the cause record (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES),
so their rows cannot disagree. Reads only."""
from __future__ import annotations

from typing import Any, Dict, Iterator, List, Tuple

from src.core.state import AuthoritativeState


def items_that_left(prior: AuthoritativeState, current: AuthoritativeState, entity: Any, source: str, source_id: Any) -> List[str]:
    """The item ids whose quantity fell on the carried stack (CARRIED_FOOD) or on the named body (CORPSE_FOOD) across the tick."""
    if source == "CARRIED_FOOD":
        before, after = prior.entities[entity.id].inventory.items, entity.inventory.items
    else:
        body_before, body_after = (prior.corpses or {}).get(source_id), (current.corpses or {}).get(source_id)
        before, after = (body_before.items if body_before else []), (body_after.items if body_after else [])
    remaining: Dict[str, float] = {}
    for stack in after:
        remaining[stack.item_id] = remaining.get(stack.item_id, 0.0) + stack.quantity
    left: List[str] = []
    for stack in before:
        if stack.quantity > remaining.get(stack.item_id, 0.0):
            left.append(stack.item_id)
    return left


def attacks(prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> Iterator[Tuple[Any, Any, str, int]]:
    """``(attacker, victim, "hit" or "kill", damage)`` for every entity-on-entity combat resolution of the tick: the attacker as it was, the victim as it is."""
    for eid, upd in (getattr(update, "entity_updates", None) or {}).items():
        combat = getattr(upd, "combat", None)
        attacker_id = getattr(combat, "attacker_id", None)
        hp_delta = getattr(combat, "hp_delta", 0)
        if attacker_id is None or hp_delta >= 0:
            continue
        victim, attacker = current.entities.get(eid), prior.entities.get(attacker_id)
        if victim is None or attacker is None:
            continue
        outcome = "kill" if getattr(combat, "outcome_kind", None) == "KILL" else "hit"
        yield attacker, victim, outcome, -int(hp_delta)
