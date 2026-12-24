"""Facts of one tick read from the two states and the update, shared by the run ledger and the cause record (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES),
so their rows cannot disagree. Reads only."""
from __future__ import annotations

from typing import Any, Dict, Iterator, List, Tuple

from src.core.health_rule import losses_of
from src.core.state import AuthoritativeState


def items_that_left(prior: AuthoritativeState, current: AuthoritativeState, entity: Any, source: str, source_id: Any) -> List[str]:
    """The item ids whose total quantity, summed over every stack, fell on the carried items (CARRIED_FOOD) or on the named body (CORPSE_FOOD) across
    the tick; each id once, in the order it was first held."""
    if source == "CARRIED_FOOD":
        before, after = prior.entities[entity.id].inventory.items, entity.inventory.items
    else:
        body_before, body_after = (prior.corpses or {}).get(source_id), (current.corpses or {}).get(source_id)
        before, after = (body_before.items if body_before else []), (body_after.items if body_after else [])
    held_before, held_after = _totals(before), _totals(after)
    return [item_id for item_id, quantity in held_before.items() if quantity > held_after.get(item_id, 0.0)]


def _totals(stacks: Any) -> Dict[str, float]:
    """Quantity per item id summed over the stacks, keyed in the order each id first appears."""
    totals: Dict[str, float] = {}
    for stack in stacks:
        totals[stack.item_id] = totals.get(stack.item_id, 0.0) + stack.quantity
    return totals


def attacks(prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> Iterator[Tuple[Any, Any, str, int]]:
    """``(attacker, victim, "hit" or "kill", damage)`` for every entity-on-entity combat resolution of the tick: the attacker as it was, the victim as it is.
    The damage is the hits' own: the land's drain is not in it, and a heal of the same tick hides neither a hit nor a kill."""
    for eid, upd in (getattr(update, "entity_updates", None) or {}).items():
        combat = getattr(upd, "combat", None)
        attacker_id = getattr(combat, "attacker_id", None)
        if attacker_id is None:
            continue
        damage = int(losses_of(combat)) - int(getattr(combat, "hazard_damage", 0) or 0)
        if damage <= 0:
            continue
        victim, attacker = current.entities.get(eid), prior.entities.get(attacker_id)
        if victim is None or attacker is None:
            continue
        outcome = "kill" if getattr(combat, "outcome_kind", None) == "KILL" else "hit"
        yield attacker, victim, outcome, damage
