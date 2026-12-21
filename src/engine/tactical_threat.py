"""
src/engine/tactical_threat.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261007-SAFETY-DISPOSITION-TRIGGERS-RETREAT-ON-SIGHT-AGENCY-07

World Rule AGENCY-07 (docs/world_rules/knowledge-agency/agency-decision.md): a cautious disposition
lowers the bar at which a threat makes a subject run, and never makes it run by itself. Flight needs a
present threat to the subject: its own wounds, a hostile adjacent or closing on it, being targeted, or
being clearly outmatched. Merely seeing a hostile somewhere is not such a threat.

`safety_retreat_warranted` is the gate of the tactical SAFETY_PRESSURE_RETREAT branch. The disposition is
`safety_pressure` (a static trait from the entity's need and drive profiles); the present threat is
`present_threat_terms`. Pure reads of already-perceived entities: no state is written here.
"""
from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, List, Sequence

from src.content.power_settings import power_settings
from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext
from src.core.state import EntityState
from src.engine.need_wake import NEED_WAKE_CADENCE

# What another body can be observed doing lives in the leaf module ``observed_acts``; imported back so existing imports from here keep working.
from src.engine.observed_acts import (  # noqa: F401
    ATTACKED_RECENTLY_WINDOW_TICKS,
    THREAT_RANGE,
    attacked_me_recently,
    closed_the_distance,
    coming_for,
    distance_to,
)
from src.engine.perceived_neighbours import uncapped_perceived
from src.engine.power_judgement import judge_power
from src.engine.starvation import STARVING_LINE

if TYPE_CHECKING:
    from src.engine.judgement_context import JudgementContext

# A subject whose safety disposition is above this is "cautious" for the SAFETY_PRESSURE_RETREAT branch (the
# value that gate has always used; content has levels 0.9 and 0.75 and below, so it separates high from the rest).
CAUTIOUS_SAFETY_PRESSURE = 0.75

# A cautious subject counts itself wounded below this fraction of max HP. It matches the apparent-power
# "wounded" boundary (power.py), and it is deliberately looser than the panic gate's 0.4 first term: the
# disposition is what lowers the bar.
WOUNDED_HP_RATIO = 0.7
# A hostile this close (Manhattan) is adjacent: it can strike the subject now (melee reach is orthogonal, MOV-07).
ADJACENT_DISTANCE = 1.0
# Near hostiles outmatch the subject when their summed band weights reach ``outmatch_ratio`` (data: ``power_settings.yaml``); each weighs ``band_step`` to the band difference.


class ThreatTerm(str, Enum):
    """The AGENCY-07 present-threat terms, named so a retreat can be explained."""

    WOUNDED = "WOUNDED"
    ADJACENT = "ADJACENT"
    TARGETED = "TARGETED"
    CLOSING = "CLOSING"
    OUTMATCHED = "OUTMATCHED"


def _is_closing(entity: EntityState, hostile: EntityState, distance_now: float) -> bool:
    """The hostile is within threat range and nearer than it was at its previous position."""
    previous = hostile.navigation.last_position
    return distance_now <= THREAT_RANGE and previous is not None and distance_now < distance_to(entity, previous)


def perceived_threats(entity: EntityState, neighbors: List[EntityState]) -> List[EntityState]:
    """Perceived LIVING neighbors the entity's appraisal counts as hostile (same predicate as
    AppraisalSystem.evaluate_emotional_state), so a retreat flees what the panic gate saw. A dead body is in the neighbour view but is not a threat."""
    sx, sy = entity.navigation.position
    return [
        n for n in neighbors
        if n.combat.alive and are_entities_hostile(entity, n, RelationContext(
            distance=abs(n.navigation.position[0] - sx) + abs(n.navigation.position[1] - sy),
            combat_engaged=True,
        ))
    ]


def present_threat_terms(entity: EntityState, hostiles: Sequence[EntityState], state: "JudgementContext") -> List[ThreatTerm]:
    """
    The AGENCY-07 threat terms that hold for `entity` given the hostiles it perceives, in a fixed order; empty when
    nothing present threatens it (seeing a distant, untargeting hostile at full health is not a threat).
    """
    tick = state.tick
    terms: List[ThreatTerm] = []
    if entity.combat.hp / max(1, entity.combat.max_hp) < WOUNDED_HP_RATIO:
        terms.append(ThreatTerm.WOUNDED)
    distances = [distance_to(entity, h.navigation.position) for h in hostiles]
    if any(d <= ADJACENT_DISTANCE for d in distances):
        terms.append(ThreatTerm.ADJACENT)
    if any(coming_for(h, entity, tick) for h in hostiles):  # PERC-02b: coming for the subject by what it can observe, never by the hostile's task
        terms.append(ThreatTerm.TARGETED)
    if any(_is_closing(entity, h, d) for h, d in zip(hostiles, distances)):
        terms.append(ThreatTerm.CLOSING)
    if _outmatched(entity, [h for h, d in zip(hostiles, distances) if d <= THREAT_RANGE], state):
        terms.append(ThreatTerm.OUTMATCHED)
    return terms


def _outmatched(entity: EntityState, near: Sequence[EntityState], state: "JudgementContext") -> bool:
    """The near hostiles together outweigh the subject. Each one weighs ``band_step`` to (its base band + its visible condition - the subject's band), read through the power seam; the company
    term is left out because the sum already counts the group. One equal hostile weighs 1, two weigh 2."""
    if not near:
        return False
    rules = power_settings()
    perceived = uncapped_perceived(entity, state)
    total = 0.0
    for hostile in near:
        judgement = judge_power(entity, hostile, state, settings=rules, perceived=perceived)
        total += rules.band_step ** (judgement.base_band + judgement.condition_delta - judgement.own_band)
    return total >= rules.outmatch_ratio


def present_threats(entity: EntityState, hostiles: Sequence[EntityState], state: "JudgementContext") -> List[EntityState]:
    """The perceived ``hostiles`` when they make a present threat to ``entity`` (`present_threat_terms` is non-empty), else none: the ONE test that a panic flight
    (`TacticalDecisionSystem`), a retreat project's adoption (`CombatRetreatScorer`) and its completion (`retreat_outcome`) share (TCK-20261031-A-RETREAT-PROJECT-OUTLIVES-ITS-THREAT)."""
    return list(hostiles) if hostiles and present_threat_terms(entity, hostiles, state) else []


def safety_retreat_warranted(entity: EntityState, hostiles: Sequence[EntityState], safety_pressure: float, state: "JudgementContext") -> bool:
    """A cautious subject retreats only from a present threat; it never retreats from a hostile merely seen."""
    return bool(hostiles) and safety_pressure > CAUTIOUS_SAFETY_PRESSURE and bool(present_threat_terms(entity, hostiles, state))


def _hit_acts_on(hostile: EntityState, subject: EntityState, tick: int) -> bool:
    """(b) The hostile is one of the bodies that took hp from the subject in its last hit, and that hit is within one brain cadence (opportunity hits included: they are hits).

    A simultaneous group hit has several attackers; each of them struck the subject (`last_hit_attackers`). Past the starving line (the subject's hunger at or above
    `STARVING_LINE`) a hit acts only while ITS hitter can still reach the subject: Manhattan distance, at the decision tick, within max(1, that hitter's
    `combat.range`), with no line-of-sight test. Each member of a group hit is judged on its own reach. A hitter that pursues or attacks the subject still acts
    through term (a). Below the line the window is as before."""
    hit_tick = subject.combat.last_hit_tick
    if hit_tick is None or hostile.id not in subject.combat.last_hit_attackers or tick - hit_tick > NEED_WAKE_CADENCE:
        return False
    if subject.biological.hunger >= STARVING_LINE:
        return distance_to(subject, hostile.navigation.position) <= max(1, hostile.combat.range)
    return True


def hostile_acts_on(hostile: EntityState, subject: EntityState, tick: int) -> bool:
    """True when `hostile` acts on `subject` by what the subject can observe: its last step closed the distance within `closing_recent_ticks`, or it hit the subject within the window (PERC-02b: the hostile's task is
    never read). A hostile that stands still and has not struck is not acting on the subject yet, adjacent or not, and one that closed and has stood or slept longer than the window stops acting (the known limit, divergence 2.211)."""
    return closed_the_distance(hostile, subject, tick) or _hit_acts_on(hostile, subject, tick)


def need_yields(entity: EntityState, hostiles: Sequence[EntityState], tick: int) -> bool:
    """True when a pressing need gives way: one of `hostiles` ACTS on `entity` (SURV-07 LAW P, memo row 88; `hostile_acts_on`).

    The other half of the one predicate pair with `need_pull.need_is_pressing`: every site that weighs a pressing need against another goal or act calls both and
    re-derives neither. `src.ai.goals.present_threat.acting_threat_to` is this predicate over the subject's perceived hostiles. Flight still reads
    `present_threat_terms` (AGENCY-07)."""
    return any(hostile_acts_on(h, entity, tick) for h in hostiles)
