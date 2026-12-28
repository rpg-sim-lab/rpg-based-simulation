"""The one test for "this neighbour is a perceived hostile or appraised as prey, threat or danger" (CONFLICT-04, decisions 44-49).

The tactical pass builds its ``hostiles`` list with it and the movement layer asks it for the engaged adjacent hostile that makes a
stored-target step a non-decision, so the decision layer and the movement layer cannot disagree about who is a hostile.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from src.core.calendar import is_night
from src.engine.appraisal import (  # noqa: F401  (callers import source_identity from here)
    Relation,
    appraise,
    can_eat,
    can_overcome,
    source_identity,
)

# The faction and engagement verdicts live in the leaf module ``body_verdicts``; they are imported back so existing imports from here keep working.
from src.engine.body_verdicts import (  # noqa: F401
    faction_hostile,
    is_engaged,
    is_wild_creature,
    perceives,
)
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.judgement_context import require_judgement_context
from src.engine.side_defence import attacked_my_side
from src.engine.tactical_threat import attacked_me_recently

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.engine.judgement_context import JudgementContext
    from src.engine.perceived_neighbours import UncappedPerceived


ATTACK_RELATIONS = frozenset({Relation.FACTION_HOSTILE, Relation.PREDATION, Relation.SIDE_ATTACKER})


def recently_fought(entity: "EntityState", other: "EntityState", tick: Optional[int]) -> bool:
    """True when either hit the other within ``engagement_hold_ticks`` (data; ``attacked_me_recently``, read both ways, so a fed attacker repositioning between blows still counts).
    Permission and engagement therefore end together. The victim's typed hit record only: no task is read, because an attempted attack always names its own target and would permit itself.
    A caller with no tick reads nothing."""
    if tick is None:
        return False
    hold = engagement_hold_ticks()
    return attacked_me_recently(entity, other, tick, hold) or attacked_me_recently(other, entity, tick, hold)


def relation(
    entity: "EntityState", other: "EntityState", source: Optional[Tuple[str, str]] = None, *, state: "JudgementContext",
    perceived: Optional["UncappedPerceived"] = None,
) -> Relation:
    """How ``entity`` regards ``other`` (decisions 47 and 49): faction hostility first, then the appraisal from properties.

    "Appraisal for all, faction for people": a faction verdict wins; otherwise PREDATION, SIDE_ATTACKER, THREATENING, WARY or NONE.

    Two limits until fighting and leaving are weighed against each other (AGENCY-07): a body that can win fights before it leaves (unless its help value leaves the motive too
    low, ``engage_motive_against``), and one that cannot win gets no target from an attack on its side. ``perceived`` is ``entity``'s
    uncapped perceived set, for a caller that already holds it."""
    night, tick = is_night(state.world_time), state.tick
    if faction_hostile(entity, other, source, night=night, tick=tick):
        return Relation.FACTION_HOSTILE
    regard = _appraised(entity, other, state, perceived)
    if regard is not Relation.PREDATION and _answers_attacker(entity, other, state) and can_overcome(entity, other, state, perceived=perceived):
        return Relation.SIDE_ATTACKER
    return regard


def _appraised(entity: "EntityState", other: "EntityState", state: "JudgementContext", perceived: Optional["UncappedPerceived"] = None) -> Relation:
    """What the appraisal from properties makes of ``other``, before the factions and the side reason: PREDATION, THREATENING, WARY or NONE."""
    if can_eat(entity, other) or can_eat(other, entity):  # else neither body feeds the other (the diet gate, which also holds each body's declared food taboos: own species, and own faction and any people for a people culture): nothing to appraise, and the perception gate is not run a second time
        return appraise(entity, other, state=state, perceived=perceived)
    return Relation.NONE


def side_is_only_reason(entity: "EntityState", other: "EntityState", state: "JudgementContext") -> bool:
    """True when the one reason ``entity`` has against ``other`` is that it attacked its own side: it is known and perceived to have, it has not hit
    ``entity`` itself (the open fight's record, or a hit within the engagement hold), and it is neither a faction enemy nor prey. No strength is asked."""
    if not entity.cognition.memory.dangers or not _answers_attacker(entity, other, state):  # the reason is read off the reports: none, no work
        return False
    record = entity.combat.fight_record
    if record is not None and record.hurt_by(other.id):
        return False
    if attacked_me_recently(other, entity, state.tick, engagement_hold_ticks()):
        return False
    if faction_hostile(entity, other, night=is_night(state.world_time), tick=state.tick):
        return False
    return _appraised(entity, other, state) is not Relation.PREDATION


def _answers_attacker(entity: "EntityState", other: "EntityState", state: "JudgementContext") -> bool:
    """True when ``entity`` perceives ``other`` and knows it attacked its own side. The reason only: whether it can win is not asked."""
    return attacked_my_side(entity, other, state.entities) and perceives(entity, other, night=is_night(state.world_time), tick=state.tick)


def perceived_hostile(entity: "EntityState", other: "EntityState", source: Optional[Tuple[str, str]] = None, *, state: "JudgementContext") -> bool:
    """True when ``other`` is an attack target of ``entity``: a faction hostile, prey it hunts, or a known attacker of its own side it can beat. WARY and THREATENING are not (they are
    avoided, never engaged), so they never enter the hostile list."""
    return relation(entity, other, source, state=state) in ATTACK_RELATIONS


def is_feeding_kill(state: "AuthoritativeState", attacker_id: Optional[int], victim: "EntityState") -> bool:
    """True when the death of ``victim`` was a kill to eat (decision 48): its killer appraised it as PREDATION, and no faction verdict made it a
    fight between peoples. Killing a person a faction rates hostile, slaughter beyond need and group fights are not feeding kills and still count
    toward trauma (ENV-07)."""
    killer = state.entities.get(attacker_id) if attacker_id is not None else None
    return killer is not None and relation(killer, victim, state=state) is Relation.PREDATION


def attack_allowed(attacker: "EntityState", target: "EntityState", faction_verdict: bool, *, state: "JudgementContext") -> bool:
    """Decisions 44 and 47, CONFLICT-03: permission to attack is a fact about the PAIR and holds both ways. An attack the factions refuse (``faction_verdict`` False) is still
    permitted when either party hit the other within the engagement hold (a typed record read both ways, never a task) or EITHER party appraises the other as PREDATION: the hunter may strike what it hunts, and what is hunted may strike its hunter. The target's current task
    never decides permission (a predator between blows carries no target, and its prey must still be allowed to hit back); whether the prey CHOOSES to strike is the decision
    layer's. It is permitted too when either party knows the other attacked its own side and perceives it, whether or not it can win: permission reads the reason, never the
    SIDE_ATTACKER relation, and gives the attacker no target. ``state`` gives the one clock (night from ``world_time``, and the tick that dates the signals the perception gate reads: a body that just moved reads moving), so the
    legality of an attack judges perception by the same clock as the decision. A faction verdict or a recent hit needs only the tick; the other branches need the whole
    ``JudgementContext`` and raises ``TypeError`` without it."""
    if is_wild_creature(attacker) or is_wild_creature(target):
        faction_verdict = False  # decision 47: appraisal decides alone when a wild creature is on either side
    if faction_verdict or recently_fought(attacker, target, getattr(state, "tick", None)):
        return True  # a recent hit either way is a fact about the pair, the same from both sides
    require_judgement_context(state)
    if Relation.PREDATION in (relation(attacker, target, state=state), relation(target, attacker, state=state)):
        return True
    return _answers_attacker(attacker, target, state) or _answers_attacker(target, attacker, state)
