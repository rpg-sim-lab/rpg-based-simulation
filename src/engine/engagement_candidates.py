"""Which body the combat-engagement phase appraises for an actor. In the engine, not the domain: it judges with `engine/hostility`."""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from src.engine.appraisal import Relation
from src.engine.hostility import (
    ATTACK_RELATIONS,
    is_wild_creature,
    recently_fought,
    relation,
    source_identity,
    swing_seen_at_me,
)

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


def select_engagement_candidate(
    actor: EntityState, nearby: List[EntityState], *, state: AuthoritativeState
) -> Tuple[Optional[EntityState], bool]:
    """
    The one body `actor` appraises this tick, as (body, is_attack_target), judged by the same test as tactical
    targeting (`engine/hostility.relation`, decision 47), nearest first. Legality is wider (see divergence 2.269).

    An attack target of `relation()` (FACTION_HOSTILE, PREDATION or SIDE_ATTACKER), the set tactical fights, wins. Only with none does a
    wild pair with a recent hit (which legality also permits) count as one: it must not take the posture from an enemy
    tactical will fight. Failing both, the nearest WARY/THREATENING body is returned with False: it informs the risk
    belief and opponent memory and never gets a posture. Otherwise (None, False).
    """
    def dist_sq(other: EntityState) -> float:
        return ((other.navigation.position[0] - actor.navigation.position[0]) ** 2
                + (other.navigation.position[1] - actor.navigation.position[1]) ** 2)

    identity = source_identity(actor)
    recent_hit: Optional[EntityState] = None
    danger: Optional[EntityState] = None
    for other in sorted(nearby, key=dist_sq):  # stable: equal distances keep the spatial query's order
        regard = relation(actor, other, identity, state=state)
        if regard in ATTACK_RELATIONS:
            return other, True
        if (recent_hit is None and (recently_fought(actor, other, state.tick) or swing_seen_at_me(actor, other, state))
                and (is_wild_creature(actor) or is_wild_creature(other))):
            recent_hit = other
        if danger is None and regard in (Relation.THREATENING, Relation.WARY):
            danger = other
    if recent_hit is not None:
        return recent_hit, True
    return danger, False
