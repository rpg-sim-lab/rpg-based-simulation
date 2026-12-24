"""The scored brain's one decision: flight, keeping away and the strike are built here, the caller's ready proposals join them, and ``choose`` compares.
The tactical pass is its caller; the goal layer and the router do not read it yet.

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
    Iterable,
    List,
    Optional,
    Sequence,
    Tuple,
)

from src.content.decision_settings import decision_settings
from src.content.power_settings import power_settings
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
from src.engine.decision.danger_reading import DangerReading
from src.engine.decision.motive import engage_motive, stamina_share
from src.engine.decision.strike_candidates import (
    chosen_target,
    may_start_on,
    pair_permitted,
)
from src.engine.domain_logic import SimulationDomainLogic
from src.engine.felt_swing import felt_lethal_attacker
from src.engine.movement import is_evasive_flight, live_action_style
from src.engine.need_pull import hunger_pull
from src.engine.observed_acts import distance_to
from src.engine.power_judgement import judge_power
from src.engine.tactical_destinations import retreat_destination

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


@dataclass(frozen=True, slots=True)
class Decision:
    """What one comparison came to: every proposal as scored and the winner, the body the strike proposal named, and the two answers' terms."""

    choice: Choice
    reading: DangerReading
    target: Optional["EntityState"]
    answers: Optional[AnswerBids]


@dataclass(frozen=True, slots=True)
class _Candidate:
    body: "EntityState"
    standing: ThreatStanding
    band_gap: int


@dataclass(frozen=True, slots=True)
class _Answers:
    proposals: Tuple[Proposal, ...]
    target: Optional["EntityState"]
    bids: AnswerBids


TieBreak = Callable[["EntityState"], Any]


def decide(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, others: Sequence[Proposal] = (), tie_break: Optional[TieBreak] = None) -> Decision:
    """Add flight (or keeping away) and the strike to ``others`` and compare them once. ``others`` are ready proposals, already left out where one is not
    offered. ``tie_break`` orders two bodies of equal strike weight (the lower key is taken)."""
    answers = _answers(entity, state, reading, tie_break)
    choice = choose((*answers.proposals, *others), _held_now(entity, reading), decision_settings())
    return Decision(choice, reading, answers.target, answers.bids)


def chosen_in_view(entity: "EntityState", reading: DangerReading) -> bool:
    """True when the body the current project chose to fight is perceived."""
    chosen = chosen_target(entity)
    return chosen is not None and any(body.id == chosen and body.combat.alive for body in reading.perceived)


def comparison_due(entity: "EntityState", reading: DangerReading) -> bool:
    """With no danger and no chosen fight in view there is nothing to compare."""
    return reading.total > 0 or chosen_in_view(entity, reading)


def may_carry_on(entity: "EntityState", reading: DangerReading) -> bool:
    """False beside a chosen fight in view, and for a retreat project while there is danger (its next step is the flight proposal)."""
    if chosen_in_view(entity, reading):
        return False
    project = _active_project(entity)
    return not (reading.total > 0 and project is not None and same_kind(project, GoalKind.COMBAT_RETREAT))


def eat_here_proposal(entity: "EntityState", subject: IntentSubject) -> Proposal:
    """A meal within reach bids the hunger pull. Which meals are offered, and from what hunger, is the caller's; ``choose``'s floor applies to all."""
    hunger = entity.biological.hunger
    pull = hunger_pull(hunger, hunger, need_rates(entity)[0], 0.0)
    return Proposal(HeldAction.EAT_HERE, subject, pull, (("hunger", hunger),))


def carry_on_proposal(entity: "EntityState", reading: DangerReading) -> Optional[Proposal]:
    """The current project's own bid, or None when it is not offered: no active project, a finished objective, a chosen fight whose target is perceived,
    or a retreat project while there is danger (its next step is the flight proposal)."""
    project = _active_project(entity)
    if project is None:
        return None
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
    """The trace row of one comparison, as plain values. Nothing writes it yet."""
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


def _answers(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, tie_break: Optional[TieBreak] = None) -> _Answers:
    """Everything about danger beyond the reading: the way out, caution, the hits counted, and the one body it would strike."""
    fled = tuple(t for t in reading.threats if t.standing is not ThreatStanding.IN_VIEW)
    body = _body_inputs(entity, state, reading, [t.body for t in fled])
    chosen = chosen_target(entity)
    candidates = _candidates(entity, state, reading, chosen)
    target, bids = _best_strike(entity, candidates, body, reading.total, chosen, tie_break)
    proposals: List[Proposal] = []
    if fled:
        acting = any(t.standing in (ThreatStanding.ENGAGED, ThreatStanding.CLOSING) for t in fled)
        subject = IntentSubject(SubjectKind.BODY, tuple(t.body.id for t in fled))
        terms: Tuple[Tuple[str, float], ...] = (("danger", reading.total), ("weight", bids.flee_weight), ("chance", bids.chance_to_get_away))
        proposals.append(Proposal(HeldAction.FLEE if acting else HeldAction.KEEP_AWAY, subject, bids.flee, terms))
    if target is not None and bids.strike is not None:
        terms = (("weight", bids.strike_weight), ("win", bids.win_chance), ("motive", bids.motive_term), ("grudge", bids.grudge_term))
        proposals.append(Proposal(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (target.id,)), bids.strike, terms))
    return _Answers(tuple(proposals), target, bids)


def _body_inputs(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, fled: Sequence["EntityState"]) -> BodyInputs:
    trauma = SimulationDomainLogic.get_region_trauma(state, entity.navigation.position)
    way_out = not fled or retreat_destination(state, entity, fled, purpose_of(entity, None, MovementMode.RETREAT)) is not None
    lethal = felt_lethal_attacker(state, entity) is not None and not is_evasive_flight(MovementMode.RETREAT, live_action_style(entity, state))
    living = {body.id for body in reading.perceived if body.combat.alive}
    record = entity.combat.fight_record
    hits = 0 if record is None else sum(o.hits_since_fleeing for o in record.opponents if o.opponent_id in living)
    return BodyInputs(
        bravery=entity.identity.personality.bravery, stamina_share=stamina_share(entity), safety=get_pressure_resolver().caution_safety(entity),
        dread=regional_dread(trauma) / REGIONAL_DREAD_MAX, counted_hits=hits, way_out=way_out, lethal_free_swing=lethal,
    )


def _candidates(entity: "EntityState", state: "AuthoritativeState", reading: DangerReading, chosen: Optional[int]) -> Iterable[_Candidate]:
    """The bodies it may strike: each acting or near threat, and the chosen target while perceived, prey or not."""
    found = [_Candidate(t.body, t.standing, t.band_gap) for t in reading.threats if t.standing is not ThreatStanding.IN_VIEW or t.body.id == chosen]
    if chosen is not None and all(c.body.id != chosen for c in found):
        for other in reading.perceived:
            if other.id == chosen and other.combat.alive:
                judged = judge_power(entity, other, state, settings=power_settings(), perceived=reading.perceived)
                found.append(_Candidate(other, ThreatStanding.IN_VIEW, judged.own_band - judged.perceived_band))
    return [c for c in found if may_start_on(entity, c.body, state, c.band_gap) and pair_permitted(entity, c.body, state)]


def _best_strike(  # noqa: PLR0913 -- the answers' inputs, one call site
    entity: "EntityState", candidates: Iterable[_Candidate], body: BodyInputs, danger_value: float, chosen: Optional[int], tie_break: Optional[TieBreak],
) -> Tuple[Optional["EntityState"], AnswerBids]:
    """The candidate with the highest strike bid; a tie goes to the higher strike weight, then the body a held STRIKE names, then ``tie_break``, then the
    nearer body, then the lower id. The held body gets no bonus here: the head start is ``choose``'s."""
    rules = decision_settings()
    held = entity.task.held_intent
    struck_at = held.subject.ids if held is not None and held.action is HeldAction.STRIKE and held.subject is not None else ()
    ranked = []
    for candidate in candidates:
        bids = answer_bids(danger_value, body, _strike_inputs(entity, candidate, chosen, rules), rules)
        other = candidate.body
        key = (-(bids.strike or 0.0), -bids.strike_weight, other.id not in struck_at, 0 if tie_break is None else tie_break(other), distance_to(entity, other.navigation.position), other.id)
        ranked.append((key, candidate.body, bids))
    if not ranked:
        return None, answer_bids(danger_value, body, None, rules)
    _, target, bids = min(ranked, key=lambda entry: entry[0])
    return target, bids


def _strike_inputs(entity: "EntityState", candidate: _Candidate, chosen: Optional[int], rules: BidRules) -> StrikeInputs:
    other_id = candidate.body.id
    record = entity.combat.fight_record
    taken = 0 if record is None else sum(o.taken for o in record.opponents if o.opponent_id == other_id)
    return StrikeInputs(
        target_id=other_id, standing=candidate.standing, band_gap=candidate.band_gap,
        motive=_chosen_motive(entity, rules) if other_id == chosen else 0.0,
        grudge=entity.social.grudge_history.get(other_id, 0.0), taken_share=taken / max(1, entity.combat.max_hp),
    )


def _chosen_motive(entity: "EntityState", rules: BidRules) -> float:
    """A hunt bids the hunger project's stored score, capped; any other chosen fight bids the engage motive."""
    project = _active_project(entity)
    if project is not None and same_kind(project, GoalKind.HUNGER):
        return carry_on_bid(project.kind, project.score, rules)
    return engage_motive(entity)
