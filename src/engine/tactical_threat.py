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
from typing import List, Optional, Sequence, Tuple

from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext
from src.core.state import EntityState
from src.domains.combat_engagement.power import apparent_power
from src.engine.engagement_hold import closing_recent_ticks
from src.engine.need_wake import NEED_WAKE_CADENCE
from src.engine.starvation import STARVING_LINE

# A subject whose safety disposition is above this is "cautious" for the SAFETY_PRESSURE_RETREAT branch (the
# value that gate has always used; content has levels 0.9 and 0.75 and below, so it separates high from the rest).
CAUTIOUS_SAFETY_PRESSURE = 0.75

# A cautious subject counts itself wounded below this fraction of max HP. It matches the apparent-power
# "wounded" boundary (power.py), and it is deliberately looser than the panic gate's 0.4 first term: the
# disposition is what lowers the bar.
WOUNDED_HP_RATIO = 0.7
# A hostile this close (Manhattan) is adjacent: it can strike the subject now (melee reach is orthogonal, MOV-07).
ADJACENT_DISTANCE = 1.0
# A hostile counts as near enough to close on, or to outmatch, the subject within this Manhattan distance.
THREAT_RANGE = 4.0
# Near hostiles outmatch the subject when their summed apparent power reaches this multiple of its own.
OUTMATCH_RATIO = 1.5


class ThreatTerm(str, Enum):
    """The AGENCY-07 present-threat terms, named so a retreat can be explained."""

    WOUNDED = "WOUNDED"
    ADJACENT = "ADJACENT"
    TARGETED = "TARGETED"
    CLOSING = "CLOSING"
    OUTMATCHED = "OUTMATCHED"


def _distance(a: EntityState, position: Tuple[float, float]) -> float:
    ax, ay = a.navigation.position
    return abs(ax - position[0]) + abs(ay - position[1])


def _is_closing(entity: EntityState, hostile: EntityState, distance_now: float) -> bool:
    """The hostile is within threat range and nearer than it was at its previous position."""
    previous = hostile.navigation.last_position
    return distance_now <= THREAT_RANGE and previous is not None and distance_now < _distance(entity, previous)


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


def present_threat_terms(entity: EntityState, hostiles: Sequence[EntityState], tick: Optional[int] = None) -> List[ThreatTerm]:
    """
    The AGENCY-07 threat terms that hold for `entity` given the hostiles it perceives, in a fixed order; empty when
    nothing present threatens it (seeing a distant, untargeting hostile at full health is not a threat).
    """
    terms: List[ThreatTerm] = []
    if entity.combat.hp / max(1, entity.combat.max_hp) < WOUNDED_HP_RATIO:
        terms.append(ThreatTerm.WOUNDED)
    distances = [_distance(entity, h.navigation.position) for h in hostiles]
    if any(d <= ADJACENT_DISTANCE for d in distances):
        terms.append(ThreatTerm.ADJACENT)
    if any(coming_for(h, entity, tick) for h in hostiles):  # PERC-02b: coming for the subject by what it can observe, never by the hostile's task
        terms.append(ThreatTerm.TARGETED)
    if any(_is_closing(entity, h, d) for h, d in zip(hostiles, distances)):
        terms.append(ThreatTerm.CLOSING)
    near_power = sum(apparent_power(h) for h, d in zip(hostiles, distances) if d <= THREAT_RANGE)
    if near_power > 0.0 and near_power >= OUTMATCH_RATIO * apparent_power(entity):
        terms.append(ThreatTerm.OUTMATCHED)
    return terms


def present_threats(entity: EntityState, hostiles: Sequence[EntityState], tick: Optional[int] = None) -> List[EntityState]:
    """The perceived ``hostiles`` when they make a present threat to ``entity`` (`present_threat_terms` is non-empty), else none: the ONE test that a panic flight
    (`TacticalDecisionSystem`), a retreat project's adoption (`CombatRetreatScorer`) and its completion (`retreat_outcome`) share (TCK-20261031-A-RETREAT-PROJECT-OUTLIVES-ITS-THREAT)."""
    return list(hostiles) if hostiles and present_threat_terms(entity, hostiles, tick) else []


def safety_retreat_warranted(entity: EntityState, hostiles: Sequence[EntityState], safety_pressure: float, tick: Optional[int] = None) -> bool:
    """A cautious subject retreats only from a present threat; it never retreats from a hostile merely seen."""
    return bool(hostiles) and safety_pressure > CAUTIOUS_SAFETY_PRESSURE and bool(present_threat_terms(entity, hostiles, tick))


def closed_the_distance(other: EntityState, subject: EntityState, tick: Optional[int]) -> bool:
    """True when ``other``'s last step closed the distance to ``subject``, it stands within ``THREAT_RANGE``, and that step is RECENT: ``other`` moved within ``closing_recent_ticks`` ticks of ``tick``
    (typed ``last_position`` and ``navigation.last_moved_tick``; what any observer sees of a body coming closer; the same bound as the CLOSING term, so a passer-by far off is not coming for the
    subject). Closing is an act only while recent: a body that closed and then stands still or sleeps stops acting (TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP;
    divergence 2.211 as amended). ``tick`` is required (no default, so a caller cannot forget it); None, or a body that never stepped (``last_moved_tick`` None, e.g. restored from a checkpoint
    that predates the field), reads not closing. It reads no task, target or mode of ``other``: a body's intent is not observable (PERC-02)."""
    moved = other.navigation.last_moved_tick
    previous = other.navigation.last_position
    if tick is None or moved is None or previous is None:
        return False
    distance_now = _distance(subject, other.navigation.position)
    if not (distance_now <= THREAT_RANGE and distance_now < _distance(subject, previous)):  # the geometry first: the settings read below happens only for a body that did close
        return False
    return 0 <= tick - moved <= closing_recent_ticks()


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
        return _distance(subject, hostile.navigation.position) <= max(1, hostile.combat.range)
    return True


# D-13 (docs/plans/deferred_tuning_decisions_register.md): how recent a hit makes its attacker "attacking me" in target selection. 10 ticks today because that equals the row 88 act-test
# window (NEED_WAKE_CADENCE); a separate constant on purpose, since the two mean different things and may be retuned apart. No test pins them equal.
ATTACKED_RECENTLY_WINDOW_TICKS = 10


def attacked_me_recently(hostile: EntityState, subject: EntityState, tick: int, window: Optional[int] = None) -> bool:
    """True when `hostile` is one of the bodies that took hp from `subject` in its last hit and that hit is within ATTACKED_RECENTLY_WINDOW_TICKS (target_score's self-defence term).

    Reads the typed hit record (`last_hit_attackers`, `last_hit_tick`); a hostile that targets the subject but has not hit it does not count."""
    hit_tick = subject.combat.last_hit_tick
    limit = ATTACKED_RECENTLY_WINDOW_TICKS if window is None else window  # read at call time: the named constant stays the one tuning point (a test changes it)
    return hit_tick is not None and hostile.id in subject.combat.last_hit_attackers and tick - hit_tick <= limit


def hostile_acts_on(hostile: EntityState, subject: EntityState, tick: int) -> bool:
    """True when `hostile` acts on `subject` by what the subject can observe: its last step closed the distance within `closing_recent_ticks`, or it hit the subject within the window (PERC-02b: the hostile's task is
    never read). A hostile that stands still and has not struck is not acting on the subject yet, adjacent or not, and one that closed and has stood or slept longer than the window stops acting (the known limit, divergence 2.211)."""
    return closed_the_distance(hostile, subject, tick) or _hit_acts_on(hostile, subject, tick)


def coming_for(other: EntityState, entity: EntityState, tick: Optional[int] = None) -> bool:
    """True when ``other`` is coming for ``entity`` by what ``entity`` can observe: ``other``'s last step closed the distance to it within ``closing_recent_ticks``, or ``other`` hit it within
    ``ATTACKED_RECENTLY_WINDOW_TICKS`` (the typed hit record). With no ``tick`` neither half reads (False). The one predicate of 'coming for me' (appraisal THREATENING, the
    TARGETED term); it reads no task, target or movement mode of ``other``."""
    return closed_the_distance(other, entity, tick) or (tick is not None and attacked_me_recently(other, entity, tick))


def need_yields(entity: EntityState, hostiles: Sequence[EntityState], tick: int) -> bool:
    """True when a pressing need gives way: one of `hostiles` ACTS on `entity` (SURV-07 LAW P, memo row 88; `hostile_acts_on`).

    The other half of the one predicate pair with `need_pull.need_is_pressing`: every site that weighs a pressing need against another goal or act calls both and
    re-derives neither. `src.ai.goals.present_threat.acting_threat_to` is this predicate over the subject's perceived hostiles. Flight still reads
    `present_threat_terms` (AGENCY-07)."""
    return any(hostile_acts_on(h, entity, tick) for h in hostiles)

