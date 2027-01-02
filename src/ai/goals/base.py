from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Protocol, Dict, Any, Optional
from src.core.state import EntityState, AuthoritativeState

from src.core.strategic import ErrandBrief, GoalKind

class NeedAccess(str, Enum):
    """Whether a need goal has a way to be met within reach (SURV-06). A typed state, so the funnel counts it and no meaning sits in a reason string.

    Per-subject and per-evaluation: it says nothing about the world (the per-kind SURV-06 need-path integrity check is separate)."""

    WAY_WITHIN_REACH = "way_within_reach"
    NO_WAY_WITHIN_REACH = "no_way_within_reach"  # nothing in the world to meet the need with (e.g. no inn)
    NO_KNOWN_WAY = "no_known_way"  # S2a (designer Q5): the subject knows no place that meets the need, so it is searching (the SEARCH step); R1 reports these ticks and the longest chain
    NO_WAY_FOUND = "no_way_found"  # S2a (owner #1045 7509610684): the subject searched every cell of its area and found no way (SEARCHED_OUT: a world fact, information; the body holds with its hunger value kept)
    TOO_DARK = "too_dark"  # S2a (owner #1045 7539283229): the subject would search but cannot see far enough now (the perception probe fails at night for a searchable food class); SEARCH is closed, the body holds, and it reopens when the probe passes. An info count, per world and kind
    NO_SEARCHABLE_FOOD = "no_searchable_food"  # S2a (owner #1045 7539420806): no food class of the subject's diet is searchable (the gate does not perceive it at side + mark by day), or the subject has no kind or no sense profile; SEARCH is closed and the body holds. An info count, per world and kind
    NO_AFFORDABLE_WAY = "no_affordable_way"  # a way exists but the subject cannot pay for it (AGENCY-03: not an actionable affordance)


class OpeningStepKind(str, Enum):
    """The steps that open a way to meet a need when none is open (decision 27); only steps the subject can actually take count."""

    FORAGE = "forage"
    SCAVENGE = "scavenge"
    HUNT = "hunt"
    EARN_THEN_BUY = "earn_then_buy"
    ASK = "ask"
    SEARCH = "search"  # S2a (designer Q5): the very last step; a subject that knows no way to meet the need walks a deterministic search leg (home when outside its range, else a cardinal sweep inside it)
    SEEK_WORK = "seek_work"  # decision 73 (SURV-06): the last step; a subject that keeps coin and has no other step goes to the town centre, where paid work or a buyer may open earn_then_buy


@dataclass(frozen=True)
class GoalScore:
    kind: GoalKind | str
    utility: float
    target_id: Optional[str] = None
    target_pos: Optional[tuple[float, float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Set only by a scorer whose goal is about a specific moving entity; copied into
    # ObjectiveState.target_entity_id at objective creation.
    target_entity_id: Optional[int] = None
    # Set only by a scorer whose goal is an errand (`ErrandAct` value); copied into ObjectiveState.errand_act at objective creation.
    errand_act: Optional[str] = None
    # Set only with a ground errand's or an ask's act; copied into ObjectiveState.errand_search.
    errand_search: Optional[ErrandBrief] = None
    # Set by need goals (hunger): whether a way to meet the need is within reach for this subject.
    need_access: Optional[NeedAccess] = None
    # Decision 27, set only when need_access says no way is open: the opening step this goal's target belongs to, or
    # `no_open_step` True when the subject has no step it can take (it stays honestly hungry; SURV-06's poverty outcome).
    opening_step: Optional[OpeningStepKind] = None
    no_open_step: bool = False
    # The part of `utility` a pressing need added (SURV-07/08); the time-of-day factor never touches it.
    escalation: float = 0.0
    # Set only when the time-of-day factor changed `utility`: what the same modifiers give without it. The winner floor reads this.
    unfactored_utility: Optional[float] = None
    # The live record this goal pursues, set by a scorer that already holds it.
    project_id: Optional[str] = None
    # How long the goal keeps the body at its target, set by a scorer that knows the act; None = the goal's data row (`hazard_settings.yaml`).
    stay_ticks: Optional[int] = None
    # Where the land is priced for a goal whose `target_pos` is None but whose target names a place; nothing walks to it.
    land_pos: Optional[tuple[float, float]] = None
    # What the land took off `utility` (`ai.goals.land_price`), for the goal-choice trace.
    land_price: float = 0.0
    # What the known danger on the way took off `utility`, beside the land.
    danger_price: float = 0.0
    # The walk goes to a fight (`target_pos` is where the enemy is): the enemies around it belong to that fight and are no price of the way.
    to_a_fight: bool = False
    # The goal stands after every other one: no boost or modifier touches its `utility`, and it is never left out for want of a free project place.
    last_resort: bool = False

    @property
    def floor_utility(self) -> float:
        """What the winner floor reads: time of day turns a goal down, it never removes it from the competition."""
        return self.utility if self.unfactored_utility is None else self.unfactored_utility

class GoalScorer(Protocol):
    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        """Calculate the utility of a goal kind for the given entity."""
        ...

class GoalRegistry:
    _scorers: Dict[str, GoalScorer] = {}
    _sorted_keys: Optional[List[str]] = None

    @classmethod
    def register(cls, kind: GoalKind | str, scorer: GoalScorer):
        """
        Registers a scorer for a specific goal kind.
        Logic ID: RPG-GOAL-001
        """
        # Validate that the kind is a valid GoalKind
        try:
            valid_kind = GoalKind(kind)
        except ValueError:
            raise ValueError(f"Invalid goal kind '{kind}'. Must be a valid GoalKind enum or value.")

        if valid_kind in cls._scorers:
            existing = cls._scorers[valid_kind]
            if existing.__class__ != scorer.__class__:
                raise ValueError(f"GoalRegistry conflict: kind '{valid_kind}' already registered to {existing.__class__}")
            return
        cls._scorers[valid_kind] = scorer
        cls._sorted_keys = None

    @classmethod
    def get_all_scores(cls, entity: EntityState, state: AuthoritativeState, reading: Optional[Any] = None) -> List[GoalScore]:
        """Every scorer's candidate. A scorer with a ``danger_reader`` is handed one danger reading of the subject, shared among them: ``reading``
        when the caller already holds it, else read here once."""
        # Return sorted by key to ensure deterministic order across ticks
        if cls._sorted_keys is None or len(cls._sorted_keys) != len(cls._scorers) or any(k not in cls._scorers for k in cls._sorted_keys):
            cls._sorted_keys = sorted(cls._scorers.keys())
        scores: List[GoalScore] = []
        for key in cls._sorted_keys:
            scorer: Any = cls._scorers[key]
            reader = getattr(scorer, "danger_reader", None)
            if reader is None:
                scores.append(scorer.score(entity, state))
                continue
            if reading is None:
                reading = reader(entity, state)
            scores.append(scorer.score(entity, state, reading))
        return scores

