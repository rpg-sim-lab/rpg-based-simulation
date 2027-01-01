"""The scored brain's one reading of danger: the subject's own list of threats, what each is doing, each one's power band against
the subject's, and one danger number.

Apart from ``threat_reading`` because the two lists it reads come from modules that import that one. Pure reads of perceived bodies: no state is written here.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, List, Tuple

from src.content.body_states import wounded_health_share
from src.content.decision_settings import decision_settings
from src.content.power_settings import power_settings
from src.core.decision_bids import BidRules, ThreatInput, ThreatStanding, danger
from src.core.held_intent import HeldAction, SubjectKind
from src.core.state import EntityState
from src.engine.body_verdicts import source_identity
from src.engine.decision.threat_reading import ADJACENT_DISTANCE
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.observed_acts import (
    THREAT_RANGE,
    attacking_me,
    closed_the_distance,
    coming_for,
    distance_to,
)
from src.engine.perceived_neighbours import UncappedPerceived, uncapped_perceived
from src.engine.power_judgement import judge_power
from src.engine.tactical_avoid import classify_neighbours
from src.engine.tactical_threat import perceived_threats

if TYPE_CHECKING:
    from src.engine.judgement_context import JudgementContext


@dataclass(frozen=True, slots=True)
class DangerThreat:
    """One threat of a ``DangerReading``: the body as perceived, what it is doing, my power band minus its band, and the acts behind the standing."""

    body: EntityState
    standing: ThreatStanding
    band_gap: int
    distance: float
    adjacent: bool
    closing: bool
    struck_me: bool  # within the engagement hold


@dataclass(frozen=True, slots=True)
class DangerReading:
    """What one body perceives around it at one tick (a transient read, never stored): every living body in ``perceived``, the ``threats`` among them by
    body id, the share of max hp the body has lost, and ``total``, the one danger number."""

    perceived: UncappedPerceived
    threats: Tuple[DangerThreat, ...]
    hurt_share: float
    total: float

    @property
    def inputs(self) -> Tuple[ThreatInput, ...]:
        """The threats as the arithmetic reads them."""
        return tuple(ThreatInput(t.body.id, t.standing, t.band_gap) for t in self.threats)


def read_danger(entity: EntityState, state: "JudgementContext") -> DangerReading:
    """The subject's threats and danger. A threat is a perceived living body that the catalog calls hostile, that the subject regards as hostile, prey,
    threatening or one to be wary of, that struck it within the engagement hold and is within reach whatever the relation, that a held flight still
    holds against, or that still follows a body keeping away from it. Each is judged once here
    (``judge_power``); a relation that rests on the appraisal also judges inside it."""
    rules = decision_settings()
    perceived = uncapped_perceived(entity, state)
    listed = _listed_ids(entity, perceived, state)
    hold = engagement_hold_ticks()
    fled = _held_against(entity, HeldAction.FLEE)
    kept_off = _held_against(entity, HeldAction.KEEP_AWAY)
    threats: List[DangerThreat] = []
    for other in sorted(perceived, key=lambda body: body.id):
        if not other.combat.alive:
            continue
        struck = attacking_me(other, entity, state.tick, hold)  # hit it, or its swing at it is under way; ``other`` is perceived
        kept = other.id in listed or (struck and _in_reach(entity, other, rules))
        if not (kept or other.id in fled or other.id in kept_off):
            continue
        threat = _read_threat(entity, other, state, perceived, struck)
        if other.id in fled and _flight_holds(entity, threat, state.tick):
            threats.append(replace(threat, standing=ThreatStanding.ENGAGED))
        elif other.id in kept_off and _still_follows(entity, threat, state.tick, listed=kept):
            threats.append(replace(threat, standing=ThreatStanding.NEAR))
        elif kept:
            threats.append(threat)
    hurt = min(1.0, max(0.0, 1.0 - entity.combat.hp / max(1, entity.combat.max_hp)))
    inputs = tuple(ThreatInput(t.body.id, t.standing, t.band_gap) for t in threats)
    return DangerReading(perceived, tuple(threats), hurt, danger(inputs, hurt, rules))


def read_as_near(reading: DangerReading, target_id: int) -> DangerReading:
    """``reading`` with the threat ``target_id``, when it is only in view, read as near: the reading a comparison about the body chosen or asked about
    is made on. Any other reading is returned as it is."""
    threats = tuple(replace(t, standing=ThreatStanding.NEAR) if t.body.id == target_id and t.standing is ThreatStanding.IN_VIEW else t for t in reading.threats)
    if threats == reading.threats:
        return reading
    weighed = replace(reading, threats=threats)
    return replace(weighed, total=danger(weighed.inputs, reading.hurt_share, decision_settings()))


def _listed_ids(entity: EntityState, perceived: UncappedPerceived, state: "JudgementContext") -> frozenset:
    """The ids the catalog or the relation makes a threat, through the two lists the tactical pass already builds (no new faction verdict site)."""
    living = [body for body in perceived if body.combat.alive]
    hood = classify_neighbours(entity, living, source_identity(entity), state, perceived)
    listed = [*perceived_threats(entity, living, state), *hood.hostiles, *hood.threatening, *hood.wary]
    return frozenset(body.id for body in listed)


def _held_against(entity: EntityState, action: HeldAction) -> Tuple[int, ...]:
    """The bodies a held ``action`` names (read for FLEE and for KEEP_AWAY)."""
    held = entity.task.held_intent
    if held is None or held.action is not action or held.subject is None or held.subject.kind is not SubjectKind.BODY:
        return ()
    return tuple(int(i) for i in held.subject.ids)


def _flight_holds(entity: EntityState, threat: DangerThreat, tick: int) -> bool:
    """A decided flight holds (owner #1093 8025134361) while the pursuer still pursues (a recent step closer, or it is attacking the runner: its
    swing under way, during which it stands still, or a hit a moment ago), at any distance it is perceived at, or while it is within
    ``THREAT_RANGE`` with a term about it. The subject's own wound is not such a term."""
    if closed_the_distance(threat.body, entity, tick, within=math.inf) or attacking_me(threat.body, entity, tick):
        return True
    return threat.distance <= THREAT_RANGE and (threat.adjacent or coming_for(threat.body, entity, tick) or threat.band_gap < 0)


def _still_follows(entity: EntityState, threat: DangerThreat, tick: int, *, listed: bool) -> bool:
    """A body kept away from is still minded, as a near threat, while its own last recent step came closer, at any distance it is perceived at.
    It raises a threat that is only in view (or one the lists no longer name) and never lowers a listed threat that stands higher. The subject's
    own step is not read."""
    if listed and threat.standing is not ThreatStanding.IN_VIEW:
        return False
    return closed_the_distance(threat.body, entity, tick, within=math.inf)


def within_engaged_reach(spot: Tuple[float, float], attacker: EntityState, rules: BidRules) -> bool:
    """A body on ``spot`` stays engaged by a blow of ``attacker``: the engaged distance, or the attacker's own range when longer."""
    return distance_to(attacker, spot) <= max(rules.engaged_distance_tiles, attacker.combat.range)


def _in_reach(entity: EntityState, other: EntityState, rules: BidRules) -> bool:
    """Close enough for a blow it struck to keep it engaged."""
    return within_engaged_reach(entity.navigation.position, other, rules)


def _read_threat(entity: EntityState, other: EntityState, state: "JudgementContext", perceived: UncappedPerceived, struck: bool) -> DangerThreat:
    judgement = judge_power(entity, other, state, settings=power_settings(), perceived=perceived)
    band_gap = judgement.own_band - judgement.perceived_band
    distance = distance_to(entity, other.navigation.position)
    closing = closed_the_distance(other, entity, state.tick)
    adjacent = distance <= ADJACENT_DISTANCE
    if struck and _in_reach(entity, other, decision_settings()):
        standing = ThreatStanding.ENGAGED
    elif closing:
        standing = ThreatStanding.CLOSING
    elif _is_near(entity, other, state.tick, adjacent=adjacent, stronger_near=band_gap < 0 and distance <= THREAT_RANGE):
        standing = ThreatStanding.NEAR
    else:
        standing = ThreatStanding.IN_VIEW
    return DangerThreat(other, standing, band_gap, distance, adjacent, closing, struck)


def _is_near(entity: EntityState, other: EntityState, tick: int, *, adjacent: bool, stronger_near: bool) -> bool:
    """A near term about this body, or the subject's own wound, which makes every threat in view near."""
    wounded = entity.combat.hp / max(1, entity.combat.max_hp) < wounded_health_share()
    return wounded or adjacent or stronger_near or coming_for(other, entity, tick)
