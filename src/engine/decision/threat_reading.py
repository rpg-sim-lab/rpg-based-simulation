"""
src/engine/decision/threat_reading.py
───────────────────────────────────────────────────────────────────────────────
The present-threat test, read in one place (World Rule AGENCY-07): flight needs a present threat to the subject: its own wounds, a hostile
adjacent or closing on it, being targeted, or being clearly outmatched. Merely seeing a hostile somewhere is not such a threat.

``read_threats`` says which terms hold for the group and what each body is doing. Which bodies count as hostile is the caller's list: the
callers ask with different lists on purpose. Pure reads of already-perceived entities: no state is written here.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Sequence, Tuple

from src.content.power_settings import power_settings
from src.core.state import EntityState
from src.engine.observed_acts import THREAT_RANGE, coming_for, distance_to
from src.engine.perceived_neighbours import uncapped_perceived
from src.engine.power_judgement import judge_power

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


@dataclass(frozen=True, slots=True)
class ThreatFacts:
    """What one hostile is doing, by what the subject can observe."""

    entity_id: int
    distance: float
    adjacent: bool
    coming_for_me: bool
    closing: bool


@dataclass(frozen=True, slots=True)
class ThreatReading:
    """One subject's reading of one list of hostiles. ``terms`` are the group's terms in a fixed order (WOUNDED is read from the subject alone, so it can be there with no hostile)."""

    terms: Tuple[ThreatTerm, ...]
    threats: Tuple[ThreatFacts, ...]

    @property
    def is_present(self) -> bool:
        """A present threat: there is a hostile, and at least one term holds."""
        return bool(self.threats) and bool(self.terms)


def read_threats(entity: EntityState, hostiles: Sequence[EntityState], state: "JudgementContext") -> ThreatReading:
    """What the ``hostiles`` the subject perceives are doing, and the AGENCY-07 terms that hold; no term when nothing present threatens it (seeing a distant, untargeting hostile at
    full health is not a threat)."""
    facts = tuple(_facts(entity, hostile, state.tick) for hostile in hostiles)
    terms = []
    if entity.combat.hp / max(1, entity.combat.max_hp) < WOUNDED_HP_RATIO:
        terms.append(ThreatTerm.WOUNDED)
    if any(f.adjacent for f in facts):
        terms.append(ThreatTerm.ADJACENT)
    if any(f.coming_for_me for f in facts):
        terms.append(ThreatTerm.TARGETED)
    if any(f.closing for f in facts):
        terms.append(ThreatTerm.CLOSING)
    if _outmatched(entity, [h for h, f in zip(hostiles, facts) if f.distance <= THREAT_RANGE], state):
        terms.append(ThreatTerm.OUTMATCHED)
    return ThreatReading(tuple(terms), facts)


def _facts(entity: EntityState, hostile: EntityState, tick: int) -> ThreatFacts:
    distance = distance_to(entity, hostile.navigation.position)
    return ThreatFacts(
        entity_id=hostile.id,
        distance=distance,
        adjacent=distance <= ADJACENT_DISTANCE,
        coming_for_me=coming_for(hostile, entity, tick),  # PERC-02b: coming for the subject by what it can observe, never by the hostile's task
        closing=_is_closing(entity, hostile, distance),
    )


def _is_closing(entity: EntityState, hostile: EntityState, distance_now: float) -> bool:
    """The hostile is within threat range and nearer than it was at its previous position."""
    previous = hostile.navigation.last_position
    return distance_now <= THREAT_RANGE and previous is not None and distance_now < distance_to(entity, previous)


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
