"""The scored brain's one decision: flight, keeping away and the strikes are built here, the caller's ready proposals join them, and ``choose`` compares.
The tactical pass decides with it; the goal layer asks it ``flee_bid`` and ``beats_keeping_away``. The router does not read it.
A body chosen to fight, or asked about for one, is read as near whenever it is in view (``_answers``).

``decide`` returns a choice, never an update; ``with_intent`` is the one writer of the held intent. The danger reading is the caller's one
``read_danger`` of the same entity and state. Other bodies are read only from that reading's perceived set.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Sequence,
    Tuple,
)

from src.content.actions import (
    action_row,
    action_settings,
    outlives_a_new_plan,
    request_of,
)
from src.content.decision_settings import decision_settings
from src.content.power_settings import power_settings
from src.core.creature_cards import card_of
from src.core.decision_bids import (
    AnswerBids,
    BidRules,
    BodyInputs,
    Choice,
    Proposal,
    ScoredProposal,
    StrikeInputs,
    ThreatStanding,
    answer_bids,
    carry_on_bid,
    choose,
)
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.strategic import (
    GoalKind,
    ProjectState,
    ProjectStatus,
    gives_direction,
    same_kind,
)
from src.core.updates import EntityUpdate, TaskUpdate
from src.engine.behavior_consumers import get_pressure_resolver
from src.engine.biological_needs import need_rates
from src.engine.cognition import REGIONAL_DREAD_MAX, regional_dread
from src.engine.decision.danger_reading import (
    DangerReading,
    DangerThreat,
    read_as_near,
    within_engaged_reach,
)
from src.engine.decision.flight_loss import flight_loss
from src.engine.decision.motive import engage_motive_against, stamina_share
from src.engine.decision.strike_candidates import (
    chosen_target,
    may_start_on,
    pair_permitted,
    sight_blocked,
)
from src.engine.domain_logic import SimulationDomainLogic
from src.engine.legality import LegalityServiceV2
from src.engine.need_pull import hunger_pull
from src.engine.observed_acts import distance_to
from src.engine.power_judgement import judge_power
from src.engine.tactical_destinations import retreat_destination
from src.engine.tactical_hold import in_swing_reach

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


@dataclass(frozen=True, slots=True)
class Decision:
    """What one comparison came to: every proposal as scored and the winner, and the terms of the two answers to danger (flight and the defence strike)."""

    choice: Choice
    reading: DangerReading
    answers: Optional[AnswerBids]

    @property
    def target(self) -> Optional["EntityState"]:
        """The body the winning proposal strikes, or None when the winner is not a strike. There can be two strike proposals, so it is read off the winner."""
        winner = self.choice.winner
        if winner is None or winner.proposal.action is not HeldAction.STRIKE or winner.proposal.subject is None:
            return None
        return next(body for body in self.reading.perceived if body.id == winner.proposal.subject.ids[0])


@dataclass(frozen=True, slots=True)
class _Candidate:
    body: "EntityState"
    standing: ThreatStanding
    band_gap: int
    motive: float = 0.0  # the motive the chosen body's strike bids; 0 for a body not chosen


@dataclass(frozen=True, slots=True)
class _Answers:
    proposals: Tuple[Proposal, ...]
    bids: AnswerBids
    reading: DangerReading


TieBreak = Callable[["EntityState"], Any]


def decide(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, others: Sequence[Proposal] = (), tie_break: Optional[TieBreak] = None) -> Decision:
    """Add flight (or keeping away) and the strikes to ``others`` and compare them once. ``others`` are ready proposals, already left out where one is not
    offered. ``tie_break`` orders two bodies of equal strike weight (the lower key is taken)."""
    answers = _answers(entity, state, reading, chosen_target(entity), tie_break)
    running = None if entity.action is None else request_of(entity.action)
    choice = choose((*answers.proposals, *others), _held_now(entity, reading), decision_settings(), _going_on_head_start(entity), running)
    return Decision(choice, answers.reading, answers.bids)


def _going_on_head_start(entity: "EntityState") -> Optional[float]:
    """The head start of going on with the running action (its row's, else the common one), or None for a body with none."""
    if entity.action is None:
        return None
    own = action_row(entity.action.action).head_start
    return action_settings().head_start if own is None else own


def flee_bid(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading) -> float:
    """What flight wins the comparison at, head start included, or 0 when anything else wins (keeping away included) or nothing is worth starting."""
    winner = _compare_answers(entity, state, reading, chosen_target(entity))
    if winner is None or winner.proposal.action is not HeldAction.FLEE:
        return 0.0
    return winner.total


def beats_keeping_away(entity: "EntityState", other: "EntityState", state: "AuthoritativeState", reading: DangerReading) -> bool:
    """True when, with ``other`` as the body chosen to fight (and so read as near whenever in view), the comparison's winner is the strike on ``other``.
    A fight not yet begun and a running one are asked this one question."""
    winner = _compare_answers(entity, state, reading, other.id)
    if winner is None or winner.proposal.action is not HeldAction.STRIKE or winner.proposal.subject is None:
        return False
    return other.id in winner.proposal.subject.ids


def chosen_in_view(entity: "EntityState", reading: DangerReading) -> bool:
    """True when the body the current project chose to fight is perceived."""
    chosen = chosen_target(entity)
    return chosen is not None and any(body.id == chosen and body.combat.alive for body in reading.perceived)


def comparison_due(entity: "EntityState", reading: DangerReading) -> bool:
    """With no danger and no chosen fight in view there is nothing to compare."""
    return reading.total > 0 or chosen_in_view(entity, reading)


def may_carry_on(entity: "EntityState", reading: DangerReading) -> bool:
    """False beside a chosen fight in view, for a goal worth nothing now (a ``GoalKind`` project scored 0 is not carried on), and for a retreat
    project while there is danger (its next step is the flight proposal)."""
    if chosen_in_view(entity, reading):
        return False
    project = _active_project(entity)
    if project is None:
        return True
    if isinstance(project.kind, GoalKind) and project.score <= 0:
        return False
    return not (reading.total > 0 and same_kind(project, GoalKind.COMBAT_RETREAT))


def eat_here_proposal(entity: "EntityState", subject: IntentSubject) -> Proposal:
    """A meal within reach bids the hunger pull. Which meals are offered, and from what hunger, is the caller's; ``choose``'s floor applies to all."""
    hunger = entity.biological.hunger
    pull = hunger_pull(hunger, hunger, need_rates(entity)[0], 0.0)
    return Proposal(HeldAction.EAT_HERE, subject, pull, (("hunger", hunger),))


def carry_on_proposal(entity: "EntityState", reading: DangerReading) -> Optional[Proposal]:
    """The current project's own bid, or None when it is not offered: no active project, a finished objective, a chosen fight whose target is perceived,
    or a retreat project while there is danger (its next step is the flight proposal). A body with a running action and no active project offers going
    on at the floor, so that the running action gets its head start; so does one whose running action no new plan stops, which is no part of the project."""
    project = _active_project(entity)
    if project is None or (entity.action is not None and outlives_a_new_plan(entity.action.action)):
        if entity.action is None or not may_carry_on(entity, reading):
            return None
        return Proposal(None, None, decision_settings().floor)
    objective = next((o for o in project.objectives if o.id == entity.strategic.current_objective_id), None)
    if objective is not None and not gives_direction(objective):
        return None
    if not may_carry_on(entity, reading):
        return None
    bid = carry_on_bid(project.kind, project.score, decision_settings())
    return Proposal(None, None, bid, (("project_score", project.score),))


def with_intent(entity: "EntityState", update: EntityUpdate, action: Optional[HeldAction], subject: Optional[IntentSubject], tick: int) -> EntityUpdate:
    """``update`` setting the held intent to ``action`` about ``subject``, or clearing it for no action. ``since_tick`` stays while both stay; an
    unchanged intent leaves ``update`` as it is."""
    held = entity.task.held_intent
    new = None
    if action is not None:
        same = held is not None and held.action is action and held.subject == subject
        new = HeldIntent(action, subject, held.since_tick if held is not None and same else tick)
    if new == held:
        return update
    task = update.task or TaskUpdate()
    return replace(update, task=replace(task, held_intent_set=new, held_intent_clear=new is None))


def comparison_row(entity_id: int, tick: int, decision: Decision) -> Dict[str, Any]:
    """The trace row of one comparison, as plain values (written by the tactical pass under ``OBS_REFLEX_TRACE``)."""
    winner = decision.choice.winner
    return {
        "tick": tick,
        "entity_id": entity_id,
        "danger": decision.reading.total,
        "threats": [{"id": t.body.id, "standing": t.standing.value, "band_gap": t.band_gap} for t in decision.reading.threats],
        "proposals": [_proposal_row(scored) for scored in decision.choice.scored],
        "winner": None if winner is None else _action_name(winner.proposal),
    }


def _action_name(proposal: Proposal) -> str:
    return "CARRY_ON" if proposal.action is None else proposal.action.value


def _proposal_row(scored: ScoredProposal) -> Dict[str, Any]:
    proposal = scored.proposal
    return {
        "action": _action_name(proposal),
        "subject": None if proposal.subject is None else {"kind": proposal.subject.kind.value, "ids": list(proposal.subject.ids)},
        "terms": dict(proposal.terms),
        "bid": proposal.bid,
        "head_start": scored.head_start,
        "total": scored.total,
    }


def _held_now(entity: "EntityState", reading: DangerReading) -> Optional[HeldIntent]:
    """The held intent, or None when it is about bodies none of which is perceived."""
    held = entity.task.held_intent
    if held is None or held.subject is None or held.subject.kind is not SubjectKind.BODY:
        return held
    return held if {body.id for body in reading.perceived} & set(held.subject.ids) else None


def _active_project(entity: "EntityState") -> Optional[ProjectState]:
    strategic = entity.strategic
    project = strategic.projects.get(strategic.current_project_id or "")
    return project if project is not None and project.status == ProjectStatus.ACTIVE else None


def _compare_answers(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, chosen: Optional[int]) -> Optional[ScoredProposal]:
    """The winner among the answers to danger and the strikes alone, compared as ``decide`` compares them."""
    answers = _answers(entity, state, reading, chosen)
    return choose(answers.proposals, _held_now(entity, reading), decision_settings()).winner


def _answers(  # noqa: PLR0913 -- the decision's inputs
    entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, chosen: Optional[int], tie_break: Optional[TieBreak] = None,
) -> _Answers:
    """Everything about danger beyond the reading: the way out, caution, what a flight would cost, and the strikes. A strike answers only the danger of the
    kind of threat it is aimed at: the defence strike (an engaged or closing body, or the chosen target when it is near) takes the danger's share, and
    a chosen target that is another body bids its motive alone. ``chosen`` (the body chosen to fight, or the one being asked about) is read as near
    whenever it is in view, for the danger and the strike alike; the reading so weighed is returned."""
    if chosen is not None:
        reading = read_as_near(reading, chosen)
    fled = tuple(t for t in reading.threats if t.standing is not ThreatStanding.IN_VIEW)
    candidates = _candidates(entity, state, reading, chosen)
    body = _body_inputs(entity, state, fled, _to_get_clear_of(entity, state, fled, candidates))
    defence = _defence_candidate(entity, state, reading, candidates, body, chosen, tie_break)
    rules = decision_settings()
    bids = answer_bids(reading.total, body, None if defence is None else _strike_inputs(entity, reading, defence), rules)
    if defence is not None and bids.chance_to_get_away == 0.0 and not _candidate_on_me(entity, state, reading, defence):
        # With no way to get away the body turns only on a threat that is on it (``_on_me``), at whatever distance: any other gets no share of the danger.
        bids = answer_bids(0.0, body, _strike_inputs(entity, reading, defence), rules)
    proposals: List[Proposal] = [_flight_proposal(fled, reading.total, bids)] if fled else []
    if defence is not None:
        proposals.append(_strike_proposal(defence.body, bids))
    picked = next((c for c in candidates if c.body.id == chosen), None)
    if picked is not None and (defence is None or defence.body.id != chosen):
        # No danger and no grudge: answered at danger 0, the bid is the motive times the chance to win.
        inputs = replace(_strike_inputs(entity, reading, picked), grudge=0.0)
        proposals.append(_strike_proposal(picked.body, answer_bids(0.0, body, inputs, rules)))
    return _Answers(tuple(proposals), bids, reading)


def _flight_proposal(fled: Sequence[DangerThreat], danger_value: float, bids: AnswerBids) -> Proposal:
    """Flee while something is engaged or closing, else keep away."""
    acting = any(t.standing in (ThreatStanding.ENGAGED, ThreatStanding.CLOSING) for t in fled)
    subject = IntentSubject(SubjectKind.BODY, tuple(t.body.id for t in fled))
    terms = (("danger", danger_value), ("weight", bids.flee_weight), ("chance", bids.chance_to_get_away))
    return Proposal(HeldAction.FLEE if acting else HeldAction.KEEP_AWAY, subject, bids.flee, terms)


def _strike_proposal(target: "EntityState", bids: AnswerBids) -> Proposal:
    assert bids.strike is not None
    terms = (("weight", bids.strike_weight), ("win", bids.win_chance), ("motive", bids.motive_term), ("grudge", bids.grudge_term))
    return Proposal(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (target.id,)), bids.strike, terms)


def _on_me(entity: "EntityState", state: "AuthoritativeState", threat: DangerThreat) -> bool:
    """``threat`` is engaged and either stands in my swing reach, or struck me within the hold with me still within its reach. A pursuer a held flight
    keeps engaged but that never hit me is not on me beyond my swing reach."""
    return threat.standing is ThreatStanding.ENGAGED and (
        in_swing_reach(state, entity, threat.body) or (threat.struck_me and within_engaged_reach(entity.navigation.position, threat.body, decision_settings())))


def _to_get_clear_of(
    entity: "EntityState", state: "AuthoritativeState", fled: Sequence[DangerThreat], candidates: Sequence[_Candidate],
) -> Sequence["EntityState"]:
    """The attackers a flight point must leave behind: every one on me (``_on_me``) while one of them can be struck, else none (with no strike to make,
    it runs what few tiles there are)."""
    on_me = tuple(t.body for t in fled if _on_me(entity, state, t))
    ids = {body.id for body in on_me}
    if not any(c.body.id in ids and not sight_blocked(entity, c.body, state) for c in candidates):
        return ()
    return on_me


def _body_inputs(
    entity: "EntityState", state: "AuthoritativeState", fled: Sequence[DangerThreat], clear_of: Sequence["EntityState"],
) -> BodyInputs:
    trauma = SimulationDomainLogic.get_region_trauma(state, entity.navigation.position)
    bodies = [t.body for t in fled]
    point = None
    if bodies and _can_step(entity, state):
        point = retreat_destination(state, entity, bodies, purpose_of(entity, None, MovementMode.RETREAT))
    way_out = not bodies or (point is not None and not any(within_engaged_reach(point, a, decision_settings()) for a in clear_of))
    on_me = {t.body.id for t in fled if _on_me(entity, state, t)}
    return BodyInputs(
        bravery=entity.identity.personality.bravery, stamina_share=stamina_share(entity), safety=get_pressure_resolver().caution_safety(entity),
        dread=regional_dread(trauma) / REGIONAL_DREAD_MAX, flight_loss=flight_loss(entity, state, fled, on_me, decision_settings()), way_out=way_out,
    )


def _can_step(entity: "EntityState", state: "AuthoritativeState") -> bool:
    """True when a tile beside the body can be stepped onto now: neither statically closed nor taken. A flight point it cannot start toward is no way out."""
    x, y = entity.navigation.position
    return any(LegalityServiceV2.verify_occupancy(tile, state, ignore_entity_id=entity.id)[0] for tile in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))


def _candidates(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, chosen: Optional[int]) -> Sequence[_Candidate]:
    """The bodies it may strike: each acting or near threat, and the chosen target while perceived, prey or not."""
    found = [_Candidate(t.body, t.standing, t.band_gap) for t in reading.threats if t.standing is not ThreatStanding.IN_VIEW]
    if chosen is not None and all(c.body.id != chosen for c in found):
        for other in reading.perceived:
            if other.id == chosen and other.combat.alive:
                judged = judge_power(entity, other, state, settings=power_settings(), perceived=reading.perceived)
                found.append(_Candidate(other, ThreatStanding.IN_VIEW, judged.own_band - judged.perceived_band))
    rules = decision_settings()
    return [replace(c, motive=_chosen_motive(entity, state, rules, c.body)) if c.body.id == chosen else c
            for c in found if may_start_on(entity, c.body, state, c.band_gap) and pair_permitted(entity, c.body, state)]


def _defence_candidate(  # noqa: PLR0913 -- the answers' inputs, one call site
    entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, candidates: Sequence[_Candidate], body: BodyInputs, chosen: Optional[int],
    tie_break: Optional[TieBreak],
) -> Optional[_Candidate]:
    """The one body the defence strike is aimed at. It answers engaged and closing threats only: the highest of those standings present, and none when
    no body of that standing is a candidate. With neither present a near body is answered only if it is the chosen target (no attack on sight). A body
    the attack law refuses for want of line of sight is not answered. Then: in
    swing reach now, on me (``_on_me``), the chosen target, the larger strike weight, the body a held STRIKE names, ``tie_break``, the nearer body, the
    lower id. A body in swing reach is already on me, and an engaged body that is neither exists only through a held flight, so "on me" reorders nothing
    else. The held body gets no bonus here: the head start is ``choose``'s."""
    standing_now = {t.standing for t in reading.threats}
    top = next((s for s in (ThreatStanding.ENGAGED, ThreatStanding.CLOSING) if s in standing_now), ThreatStanding.NEAR)
    pool = [c for c in candidates if c.standing is top and (top is not ThreatStanding.NEAR or c.body.id == chosen) and not sight_blocked(entity, c.body, state)]
    rules = decision_settings()
    held = entity.task.held_intent
    struck_at = held.subject.ids if held is not None and held.action is HeldAction.STRIKE and held.subject is not None else ()

    def order(candidate: _Candidate) -> Tuple[Any, ...]:
        other = candidate.body
        weight = answer_bids(reading.total, body, _strike_inputs(entity, reading, candidate), rules).strike_weight
        return (not in_swing_reach(state, entity, other), not _candidate_on_me(entity, state, reading, candidate), other.id != chosen, -weight,
                other.id not in struck_at, 0 if tie_break is None else tie_break(other), distance_to(entity, other.navigation.position), other.id)

    return min(pool, key=order, default=None)


def _candidate_on_me(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, candidate: _Candidate) -> bool:
    return any(t.body.id == candidate.body.id and _on_me(entity, state, t) for t in reading.threats)


def _one_blow_from_death(entity: "EntityState", reading: DangerReading, target_id: int) -> bool:
    """True when the shares of the last hit that came from a living perceived body now engaged or closing, or from ``target_id``, reach the hp left."""
    acting = {t.body.id for t in reading.threats if t.standing in (ThreatStanding.ENGAGED, ThreatStanding.CLOSING)} | {target_id}
    counted = acting & {body.id for body in reading.perceived if body.combat.alive}
    felt = sum(share for attacker, share in zip(entity.combat.last_hit_attackers, entity.combat.last_hit_damages) if attacker in counted)
    return felt > 0 and felt >= entity.combat.hp


def _strike_inputs(entity: "EntityState", reading: DangerReading, candidate: _Candidate) -> StrikeInputs:
    other_id = candidate.body.id
    record = entity.combat.fight_record
    taken = 0 if record is None else sum(o.taken for o in record.opponents if o.opponent_id == other_id)
    return StrikeInputs(
        target_id=other_id, standing=candidate.standing, band_gap=candidate.band_gap,
        motive=candidate.motive,
        grudge=card_of(entity.social, other_id).grudge, taken_share=taken / max(1, entity.combat.max_hp),
        one_blow_from_death=_one_blow_from_death(entity, reading, other_id),
    )


def _chosen_motive(entity: "EntityState", state: "AuthoritativeState", rules: BidRules, other: "EntityState") -> float:
    """A hunt bids the hunger project's stored score, capped; any other chosen fight bids the engage motive against that body."""
    project = _active_project(entity)
    if project is not None and same_kind(project, GoalKind.HUNGER) and other.id == chosen_target(entity):
        return carry_on_bid(project.kind, project.score, rules)
    return engage_motive_against(entity, other, state)
