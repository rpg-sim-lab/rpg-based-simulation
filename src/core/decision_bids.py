"""The arithmetic of the scored brain: danger, the two answers to it, the carry-on bid and the one comparison. Called by ``src.engine.decision``.

Plain numbers and ids in, plain numbers out: no entity, state, catalog or clock. Every number is in ``BidRules``, loaded from data by ``src.content.decision_settings``
(core cannot import content). ``band_gap`` is always my power band minus the other's, so a positive gap means I am the stronger."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional, Sequence, Tuple

from src.core.action_record import ActionRequest
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject
from src.core.strategic import ProjectKind


@dataclass(frozen=True, slots=True)
class BidRules:
    """The numbers of the comparison; ``data/content/strategy/decision_settings.yaml`` says what each one means."""

    floor: float
    danger_cap: float
    struck_minimum: float
    near_danger: float
    harm_weaker: float
    harm_equal: float
    harm_one_stronger: float
    harm_two_stronger: float
    hurt_share_weight: float
    engaged_distance_tiles: int
    caution_base: float
    caution_safety_weight: float
    dread_caution_max: float
    flight_way_tiles: float
    flight_blow_share: float
    resolve_bravery_base: float
    resolve_bravery_weight: float
    resolve_stamina_base: float
    resolve_stamina_weight: float
    win_stronger: float
    win_equal: float
    win_one_weaker: float
    win_two_weaker: float
    head_start: float
    grudge_max: float
    carry_on_cap: float
    pressing_need: float
    at_hand_food_line: float
    engage_motive_base: float
    engage_motive_bravery_weight: float
    engage_motive_stamina_weight: float
    engage_motive_life_stage_factor: Mapping[str, float]
    score_scale_goal: float
    score_scale_adventure: float
    hunger_need_floor: float


class ThreatStanding(str, Enum):
    """What a threat is doing. Engaged and closing threats add up; of the near ones only the worst counts."""

    ENGAGED = "ENGAGED"
    CLOSING = "CLOSING"
    NEAR = "NEAR"
    IN_VIEW = "IN_VIEW"


@dataclass(frozen=True, slots=True)
class ThreatInput:
    """One perceived threat."""

    body_id: int
    standing: ThreatStanding
    band_gap: int


@dataclass(frozen=True, slots=True)
class BodyInputs:
    """The deciding body. ``safety`` and ``dread`` are 0..1; ``flight_loss`` is the health a flight is expected to cost, as a multiple of the health left."""

    bravery: float
    stamina_share: float
    safety: float
    dread: float = 0.0
    flight_loss: float = 0.0
    way_out: bool = True


@dataclass(frozen=True, slots=True)
class StrikeInputs:
    """The one body it could strike. ``motive`` is the bid of a fight it chose (0 for none); ``grudge`` is the stored grudge and ``taken_share`` the
    damage this opponent dealt in the open fight as a share of max hp. ``one_blow_from_death`` is True when the last felt blow of the bodies now acting
    on the deciding body, or of this target, is at least its hp: the chance to win is then that against a foe two bands stronger."""

    target_id: int
    standing: ThreatStanding
    band_gap: int
    motive: float = 0.0
    grudge: float = 0.0
    taken_share: float = 0.0
    one_blow_from_death: bool = False


@dataclass(frozen=True, slots=True)
class Chase:
    """One flight from one pursuer. Paces are ticks a tile, so the smaller is the faster; ``gap`` is the tiles the foe is short of its reach and ``inside``
    the tiles the body stands inside it."""

    own_pace: float
    foe_pace: float
    gap: float = 0.0
    inside: float = 0.0


@dataclass(frozen=True, slots=True)
class AnswerBids:
    """The bids of the two answers to danger, with their terms. ``strike`` is None when there is nobody to strike."""

    flee: float
    strike: Optional[float]
    flee_weight: float
    strike_weight: float
    chance_to_get_away: float
    win_chance: float
    motive_term: float
    grudge_term: float


@dataclass(frozen=True, slots=True)
class Proposal:
    """One thing the body could do. ``action`` None is carry on, which holds no intent. ``request`` is the action record it would ask for, if it would ask for one."""

    action: Optional[HeldAction]
    subject: Optional[IntentSubject]
    bid: float
    terms: Tuple[Tuple[str, float], ...] = ()
    request: Optional[ActionRequest] = None


@dataclass(frozen=True, slots=True)
class ScoredProposal:
    """A proposal with the head start it got and the total it was compared at."""

    proposal: Proposal
    head_start: float
    total: float


@dataclass(frozen=True, slots=True)
class Choice:
    """The winner (None when nothing was worth starting) and every proposal as scored, in the order given."""

    winner: Optional[ScoredProposal]
    scored: Tuple[ScoredProposal, ...]


def _harm_step(band_gap: int, rules: BidRules) -> float:
    if band_gap > 0:
        return rules.harm_weaker
    if band_gap == 0:
        return rules.harm_equal
    if band_gap == -1:
        return rules.harm_one_stronger
    return rules.harm_two_stronger


def expected_blow_share(band_gap: int, rules: BidRules) -> float:
    """The share of its largest health a body expects one blow of a foe to take, by the bands alone."""
    return rules.flight_blow_share * _harm_step(band_gap, rules)


def blows_on_the_way(chase: Chase, interval: int, rules: BidRules) -> int:
    """The blows the pursuer of ``chase`` lands, ``interval`` ticks apart, while the body gets ``flight_way_tiles`` away. They count only once the foe has
    caught up: a faster foe from when it has closed the gap, an equal one only when there is no gap, a slower one only until the body has drawn out of reach."""
    own_pace, foe_pace, gap = chase.own_pace, chase.foe_pace, chase.gap
    way = rules.flight_way_tiles * own_pace
    if foe_pace < own_pace:
        return max(0, int((way - gap * own_pace * foe_pace / (own_pace - foe_pace)) // interval))
    if gap > 0:
        return 0
    if foe_pace > own_pace:
        way = min(way, (1 + chase.inside) * own_pace * foe_pace / (foe_pace - own_pace))
    return int(way // interval)


def _win_chance(strike: StrikeInputs, rules: BidRules) -> float:
    if strike.one_blow_from_death:
        return rules.win_two_weaker
    if strike.band_gap > 0:
        return rules.win_stronger
    if strike.band_gap == 0:
        return rules.win_equal
    if strike.band_gap == -1:
        return rules.win_one_weaker
    return rules.win_two_weaker


def danger(threats: Sequence[ThreatInput], hurt_share: float, rules: BidRules) -> float:
    """One number for the threats in view, up to the cap. ``hurt_share`` is the share of max hp the body has lost."""
    acting = 0.0
    near = 0.0
    for threat in threats:
        if threat.standing is ThreatStanding.IN_VIEW:
            continue
        harm = min(1.0, _harm_step(threat.band_gap, rules) + rules.hurt_share_weight * hurt_share)
        if threat.standing is ThreatStanding.ENGAGED:
            acting += max(rules.struck_minimum, rules.danger_cap * harm)
        elif threat.standing is ThreatStanding.CLOSING:
            acting += rules.danger_cap * harm
        else:
            near = max(near, rules.near_danger * harm)
    return min(rules.danger_cap, max(acting, near))


def _caution(safety: float, dread: float, rules: BidRules) -> float:
    return rules.caution_base + rules.caution_safety_weight * safety + rules.dread_caution_max * dread


def _resolve(bravery: float, stamina_share: float, rules: BidRules) -> float:
    return ((rules.resolve_bravery_base + rules.resolve_bravery_weight * bravery)
            * (rules.resolve_stamina_base + rules.resolve_stamina_weight * stamina_share))


def _grudge_term(strike: StrikeInputs, rules: BidRules) -> float:
    """Only against an engaged or closing target, and only the grudge from before this fight: subtract what this fight added, then cap."""
    if strike.standing not in (ThreatStanding.ENGAGED, ThreatStanding.CLOSING):
        return 0.0
    return rules.grudge_max * min(1.0, max(0.0, strike.grudge - strike.taken_share))


def answer_bids(danger_value: float, body: BodyInputs, strike: Optional[StrikeInputs], rules: BidRules) -> AnswerBids:
    """Flee and strike answer the same danger: the larger weight bids all of it, the other its share. A chosen fight's motive (times the chance to win,
    at most 1) and a grudge add to the strike bid. The chance to get away is the health left against that plus the loss a flight is expected to cost,
    so it is 0 only with no way out."""
    chance = 1.0 / (1.0 + body.flight_loss) if body.way_out else 0.0
    flee_weight = _caution(body.safety, body.dread, rules) * chance
    win = 0.0 if strike is None else _win_chance(strike, rules)
    strike_weight = 0.0 if strike is None else _resolve(body.bravery, body.stamina_share, rules) * win
    larger = max(flee_weight, strike_weight)
    flee = danger_value * flee_weight / larger if larger > 0 else 0.0
    if strike is None:
        return AnswerBids(flee, None, flee_weight, strike_weight, chance, win, 0.0, 0.0)
    share = danger_value * strike_weight / larger if larger > 0 else 0.0
    motive_term = strike.motive * min(1.0, win)
    grudge_term = _grudge_term(strike, rules)
    return AnswerBids(flee, share + motive_term + grudge_term, flee_weight, strike_weight, chance, win, motive_term, grudge_term)


def motive_for_engaging(bravery: float, stamina_share: float, rules: BidRules) -> float:
    """How much a body wants a fight it picks."""
    wish = rules.engage_motive_base + rules.engage_motive_bravery_weight * bravery + rules.engage_motive_stamina_weight * stamina_share
    return max(0.0, wish)


def score_scale_max(kind: object, rules: BidRules) -> float:
    """The score ceiling of the system that produced ``kind``, by its enum class (ProjectKind and GoalKind share some string values)."""
    return rules.score_scale_adventure if isinstance(kind, ProjectKind) else rules.score_scale_goal


def carry_on_bid(kind: object, score: float, rules: BidRules) -> float:
    """The current project's score on the goal scale, capped."""
    return min(rules.carry_on_cap, score / score_scale_max(kind, rules) * rules.score_scale_goal)


def _same_as_held(proposal: Proposal, held: Optional[HeldIntent]) -> bool:
    """Same action, and a subject id in common, or both without a subject."""
    if held is None or proposal.action is not held.action:
        return False
    if proposal.subject is None or held.subject is None:
        return proposal.subject is held.subject
    return proposal.subject.kind is held.subject.kind and bool(set(proposal.subject.ids) & set(held.subject.ids))


def _going_on_index(proposals: Sequence[Proposal], running: Optional[ActionRequest]) -> Optional[int]:
    """Which one proposal is going on with the running action: the first that asks for exactly it, else carry on."""
    asks = next((i for i, p in enumerate(proposals) if running is not None and p.request == running), None)
    return asks if asks is not None else next((i for i, p in enumerate(proposals) if p.action is None), None)


def _held_bonus(proposal: Proposal, is_held: bool, rules: BidRules, going_on: Optional[float]) -> float:
    """The head start ``proposal`` gets."""
    start = rules.head_start if going_on is None else going_on
    return start if is_held and proposal.bid >= rules.floor else 0.0


def choose(
    proposals: Sequence[Proposal], held: Optional[HeldIntent], rules: BidRules, going_on: Optional[float] = None, running: Optional[ActionRequest] = None,
) -> Choice:
    """The one comparison, and the only place the head start is added.

    ``going_on`` is the head start of a running action, and ``running`` what that action answers: the proposal asking for exactly it, else carry on, is then the
    held one, gets it in place of the rules' own, and ``held`` is not read.
    The held action gets the head start while its own bid is at the floor or above. An action bidding under the floor cannot win; carry on can.
    A tie keeps the held action, then goes by ``HeldAction.rank`` with carry on last, then by subject ids."""
    scored = []
    keyed = []
    going_on_at = None if going_on is None else _going_on_index(proposals, running)
    for index, proposal in enumerate(proposals):
        is_held = _same_as_held(proposal, held) if going_on is None else index == going_on_at
        bonus = _held_bonus(proposal, is_held, rules, going_on)
        entry = ScoredProposal(proposal, bonus, proposal.bid + bonus)
        scored.append(entry)
        if proposal.action is not None and proposal.bid < rules.floor:
            continue
        rank = len(HeldAction) if proposal.action is None else proposal.action.rank
        subject = ("", ()) if proposal.subject is None else (proposal.subject.kind.value, proposal.subject.ids)
        keyed.append(((-entry.total, not is_held, rank, subject), entry))
    winner = min(keyed, key=lambda pair: pair[0])[1] if keyed else None
    return Choice(winner, tuple(scored))


def broken_checks(rules: BidRules) -> Tuple[str, ...]:
    """The names of the design's checks that ``rules`` break (empty when the numbers are usable). Every term is linear in each property, so the
    extremes are at bravery, stamina and safety 0 and 1. The checks are asked for a foe the body can outrun (chance to get away 1)."""
    unit = (0.0, 1.0)
    resolves = [_resolve(b, s, rules) for b in unit for s in unit]
    cautions = [_caution(x, d, rules) for x in unit for d in unit]
    wins = (rules.win_stronger, rules.win_equal, rules.win_one_weaker, rules.win_two_weaker)
    rested = [_resolve(b, 1.0, rules) for b in unit]
    # A grudge must stay under what a flight has over a held strike, against a foe one band stronger or more; the tighter of the two bands rules.
    stronger = ((rules.harm_one_stronger, rules.win_one_weaker), (rules.harm_two_stronger, rules.win_two_weaker))
    grudge_needed = min(min(rules.danger_cap, rules.danger_cap * harm) * (1.0 - max(resolves) * win / min(cautions)) for harm, win in stronger)
    checks = (
        ("cornered_body_fights", min(resolves) * min(wins) > 0 and rules.struck_minimum >= rules.floor),
        ("stronger_rested_body_fights", min(rested) * rules.win_stronger > max(cautions)),
        ("equal_or_weaker_body_flees", max(resolves) * max(wins[1:]) < min(cautions)),
        ("being_struck_beats_eating", min(rules.struck_minimum, rules.danger_cap) > rules.carry_on_cap + rules.head_start),
        ("near_threat_never_beats_pressing_need", rules.near_danger < rules.pressing_need),
        ("grudge_alone_never_stands_against_stronger", rules.grudge_max + rules.head_start < grudge_needed),
        ("carry_on_cap_below_struck_minimum", rules.carry_on_cap < rules.struck_minimum),
    )
    return tuple(name for name, holds in checks if not holds)
