"""Facts of one tick read from the two states and the update, shared by the run ledger and the cause record (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES),
so their rows cannot disagree. Reads only."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterator, List, Optional, Tuple

from src.ai.goals.food_observation import identity_of
from src.core.death_cause import DeathCause
from src.core.health_rule import losses_of
from src.core.items import food_class
from src.core.state import AuthoritativeState

REMOVED = "REMOVED"
KILLED = (DeathCause.COMBAT, DeathCause.DEFEAT)


@dataclass(frozen=True, slots=True)
class DeathFact:
    """One body's death as the records read it.

    ``cause`` is the death record's cause value, or ``REMOVED`` for a body gone from the state with no death record. ``last_attacker_id`` is the death
    record's last body to take hp (for a removal, the body's own ``last_attacker_id``). ``killer`` is set only for a COMBAT or DEFEAT death whose attacker
    is in the prior state, with the attacker identity the cause record writes (``eid``, ``species``, ``culture``); a reader that remembers bodies already
    gone may name an attacker that is not.
    """

    body_id: int
    tick: int
    cause: str
    hazard_kind: Optional[str]
    last_attacker_id: Optional[int]
    killer: Optional[Dict[str, Any]]


def death_fact(prior: AuthoritativeState, current: AuthoritativeState, eid: int) -> Optional[DeathFact]:
    """The death of ``eid`` when its death record appears this tick: it has one in ``current`` and had none in ``prior`` (or was not there)."""
    record = current.entities[eid].lifecycle.death_record
    before = prior.entities.get(eid)
    if record is None or (before is not None and before.lifecycle.death_record is not None):
        return None
    killer = None
    if record.cause in KILLED:
        attacker = prior.entities.get(record.last_attacker_id) if record.last_attacker_id is not None else None
        if attacker is not None:
            species, culture = identity_of(attacker)
            killer = {"eid": record.last_attacker_id, "species": species, "culture": culture}
    return DeathFact(body_id=eid, tick=current.tick, cause=record.cause.value, hazard_kind=record.hazard_kind, last_attacker_id=record.last_attacker_id,
                     killer=killer)


def removal_fact(prior: AuthoritativeState, current: AuthoritativeState, eid: int) -> Optional[DeathFact]:
    """The end of ``eid`` when it is in ``prior``, gone from ``current``, and had no death record: alive or not, it ended unrecorded."""
    before = prior.entities.get(eid)
    if before is None or eid in current.entities or before.lifecycle.death_record is not None:
        return None
    return DeathFact(body_id=eid, tick=current.tick, cause=REMOVED, hazard_kind=None, last_attacker_id=before.combat.last_attacker_id, killer=None)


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


def loot_food(update: Any, corpses_before: Dict[int, Any], corpses_after: Dict[int, Any], bags_before: Dict[int, Any],
              bags_after: Dict[int, Any]) -> Dict[Tuple[int, int], List[dict]]:
    """``(looter, corpse) -> food stacks`` for every accepted CORPSE loot of the tick. A looter is credited with what its bag gained, out of what left the
    body; one stock per body is counted down in the resolver's order (looter id), so the rows of one body never add up to more than left it."""
    left: Dict[int, Dict[str, float]] = {}
    found: Dict[Tuple[int, int], List[dict]] = {}
    for eid, corpse in _loots(update, corpses_before, bags_after):
        if corpse.id not in left:
            left[corpse.id] = _left_the_body(corpse, corpses_after.get(corpse.id))
        held, holds = _totals(bags_before[eid]), _totals(bags_after[eid])
        took = {item: max(0, min(n, holds.get(item, 0) - held.get(item, 0))) for item, n in left[corpse.id].items()}
        left[corpse.id] = {item: n - took[item] for item, n in left[corpse.id].items()}
        found[(eid, corpse.id)] = [{"item": item, "quantity": n} for item, n in sorted(took.items()) if n > 0 and food_class(item) is not None]
    return found


def _loots(update: Any, corpses_before: Dict[int, Any], bags_after: Dict[int, Any]) -> Iterator[Tuple[int, Any]]:
    """``(looter, corpse as it was)`` of every accepted CORPSE loot, in looter id order."""
    for eid in sorted(update.entity_updates or {}):
        for result in update.entity_updates[eid].intent_results or ():
            corpse = corpses_before.get(result.source_id) if result.accepted and result.source_kind == "CORPSE" else None
            if corpse is not None and eid in bags_after:
                yield eid, corpse


def _left_the_body(before: Any, after: Any) -> Dict[str, float]:
    """Units per item that the body held and holds no more (all of them when the body is gone)."""
    still = _totals(after.items) if after is not None else {}
    return {item: n - still.get(item, 0) for item, n in _totals(before.items).items()}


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


def blows_of(update: Any, attacker_id: int, victim_id: int) -> List[Any]:
    """The tick's damaging blows of one attacker at one victim of ``attacks``."""
    return [b for b in update.entity_updates[victim_id].combat.fight_blows if b.attacker_id == attacker_id]


def struck_with(blows: List[Any]) -> Dict[str, List[str]]:
    """What ``blows`` were struck with, for a record's row: ``skills`` the skill ids and ``normal_attacks`` the rows of the ordinary blows, each left out when none.
    Read from the blows alone, never from what the attacker holds now."""
    found = {"skills": [b.skill_id for b in blows if b.skill_id], "normal_attacks": [b.normal_attack_id for b in blows if b.normal_attack_id]}
    return {key: ids for key, ids in found.items() if ids}
