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
    source_identity,
    strong_enough_to_stand,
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
from src.engine.observed_acts import attacking_me, swinging_at
from src.engine.side_defence import perceives_attacker_of_my_side
from src.engine.tactical_threat import attacked_me_recently

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.engine.judgement_context import JudgementContext
    from src.engine.perceived_neighbours import UncappedPerceived


ATTACK_RELATIONS = frozenset({Relation.FACTION_HOSTILE, Relation.PREDATION, Relation.SIDE_ATTACKER})


def swing_seen_at_me(entity: "EntityState", other: "EntityState", state: "JudgementContext") -> bool:
    """True when ``other``'s swing at ``entity`` is under way and ``entity`` perceives ``other``. It counts as a hit would, for ``entity`` only: its own swing at ``other`` permits
    it nothing, because an attack would permit itself."""
    return swinging_at(other, entity) and perceives(entity, other, night=is_night(state.world_time), tick=state.tick)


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

    Two limits until fighting and leaving are weighed against each other (AGENCY-07): a body strong enough to stand (``strong_enough_to_stand``) is given the attacker as a target
    before it leaves (unless its help value leaves the motive too low, ``engage_motive_against``), and a weaker one gets no target from an attack on its side. ``perceived`` is ``entity``'s
    uncapped perceived set, for a caller that already holds it."""
    night, tick = is_night(state.world_time), state.tick
    if faction_hostile(entity, other, source, night=night, tick=tick):
        return Relation.FACTION_HOSTILE
    regard = Relation.NONE
    if can_eat(entity, other) or can_eat(other, entity):  # else neither body feeds the other (the diet gate, which also holds each body's declared food taboos: own species, and own faction and any people for a people culture): nothing to appraise, and the perception gate is not run a second time
        regard = appraise(entity, other, state=state, perceived=perceived)
    if (regard is not Relation.PREDATION and perceives_attacker_of_my_side(entity, other, state, wild_only=True)
            and strong_enough_to_stand(entity, other, state, perceived=perceived)):
        return Relation.SIDE_ATTACKER
    return regard


def side_is_only_reason(entity: "EntityState", other: "EntityState", state: "JudgementContext") -> bool:
    """True when the one reason ``entity`` has against ``other`` is that it attacked its own side: it is known and perceived to have, it has not hit
    ``entity`` itself (the open fight's record, a hit within the engagement hold, or a swing under way at it), and it is not prey. One of the two is always a wild creature here (``attacked_my_side``), so no
    faction verdict can be a second reason. The answer is the same at any strength."""
    if not perceives_attacker_of_my_side(entity, other, state, wild_only=True):  # a body with no report stops here
        return False
    record = entity.combat.fight_record
    if record is not None and record.hurt_by(other.id):
        return False
    if attacking_me(other, entity, state.tick, engagement_hold_ticks()):  # perceived: asked above
        return False
    return not (can_eat(entity, other) and appraise(entity, other, state=state) is Relation.PREDATION)


def perceived_hostile(entity: "EntityState", other: "EntityState", source: Optional[Tuple[str, str]] = None, *, state: "JudgementContext") -> bool:
    """True when ``other`` is an attack target of ``entity``: a faction hostile, prey it hunts, or a known attacker of its own side it is strong enough to stand against. WARY and THREATENING are not (they are
    avoided, never engaged), so they never enter the hostile list."""
    return relation(entity, other, source, state=state) in ATTACK_RELATIONS


def has_reason_to_fight_wild(entity: "EntityState", other: "EntityState", *, state: "JudgementContext") -> bool:
    """True when ``entity`` has a reason of its own to go and fight ``other``, for a pair with a wild creature on either side: ``other`` is a known attacker of its side it can stand
    against, either hit the other lately (``recently_fought``), ``other``'s swing at it is seen (``swing_seen_at_me``), or ``other`` hunts ``entity``. Prey is no reason here: hunger finds, chases and strikes it, so a second goal for it
    would send a feeding hunter on to the next body. ``attack_allowed`` is wider (it permits a blow on prey, and one when only the OTHER has a reason), so the goal layer does not
    read it. No faction verdict enters: a pair with a wild creature gets none."""
    return ((perceives_attacker_of_my_side(entity, other, state, wild_only=True) and strong_enough_to_stand(entity, other, state))
            or recently_fought(entity, other, state.tick) or swing_seen_at_me(entity, other, state)
            or appraise(other, entity, state=state) is Relation.PREDATION)


def is_feeding_kill(state: "AuthoritativeState", attacker_id: Optional[int], victim: "EntityState") -> bool:
    """True when the death of ``victim`` was a kill to eat (decision 48): its killer appraised it as PREDATION, and no faction verdict made it a
    fight between peoples. Killing a person a faction rates hostile, slaughter beyond need and group fights are not feeding kills and still count
    toward trauma (ENV-07)."""
    killer = state.entities.get(attacker_id) if attacker_id is not None else None
    return killer is not None and relation(killer, victim, state=state) is Relation.PREDATION


def attack_allowed(attacker: "EntityState", target: "EntityState", faction_verdict: bool, *, state: "JudgementContext") -> bool:
    """Decisions 44 and 47, CONFLICT-03: permission to attack is a fact about the PAIR and holds both ways. An attack the factions refuse (``faction_verdict`` False) is still
    permitted when either party hit the other within the engagement hold (a typed record read both ways, never a task), when ``attacker`` sees ``target``'s swing at it
    (``swing_seen_at_me``; one way only, see there) or EITHER party appraises the other as PREDATION: the hunter may strike what it hunts, and what is hunted may strike its hunter. The target's current task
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
    if swing_seen_at_me(attacker, target, state):
        return True
    if Relation.PREDATION in (relation(attacker, target, state=state), relation(target, attacker, state=state)):
        return True
    return (perceives_attacker_of_my_side(attacker, target, state, wild_only=True)
            or perceives_attacker_of_my_side(target, attacker, state, wild_only=True))
