"""
src/observability/cognition/goal_choice_trace.py
───────────────────────────────────────────────────────────────────────────────
Typed record of one goal competition (TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP).

One ``GoalChoiceRecord`` per call of the tier-5 goal competition in ``StrategicIntelligenceSystem.evaluate_strategic_intent``:
every goal kind that scored above zero after the routine, leadership and modifier passes, in the competition's own order, with
the kind that won. Report-only: it holds numbers and enum values copied from objects the competition already built; it never
reads the clock, draws random numbers or touches simulation state. Contract: docs/observability/goal_choice_trace_contract.md.

``winner`` is the top of the competition, **not necessarily the adopted project** (lock t+10, switch margin): see the contract.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.core.active_goal_choice_trace import TIER5_WINNER_UTILITY_FLOOR, NotTaken

SCHEMA_VERSION = 1
_ROUND = 4


class GoalChoiceOutcome(str, Enum):
    """What happened to one candidate in the competition."""

    WINNER = "winner"
    LOWER_RANK = "lower_rank"  # passes the floor and has a target, but a candidate above it won
    BELOW_FLOOR = "below_floor"  # utility under the floor
    NO_TARGET = "no_target"  # at or over the floor, but no target id and no target position
    NO_FREE_PLACE = "no_free_place"  # would qualify, but it needs a new project place and none is free: left out before the pick
    SERVED_BY_CURRENT = "served_by_current"  # the live current project already serves it, so that project goes on


@dataclass(frozen=True)
class GoalChoiceCandidate:
    """One scored goal in the competition, as the trace records it."""

    kind: str
    utility: float
    base_utility: Optional[float]  # the scorer's own utility before routine/role/leadership/modifier passes; None without a 1:1 match
    rank: int  # 1-based position in the competition's sort order
    target_id: Optional[str]
    has_position: bool
    outcome: GoalChoiceOutcome
    from_committed_intention: bool
    land_price: float  # what the land of the goal took off its score before the modifiers; 0 for a goal the land costs nothing
    danger_price: float  # the same for the known danger on the way

    def to_dict(self) -> Dict[str, Any]:
        """JSON-ready form; floats rounded to four places."""
        return {
            "kind": self.kind,
            "utility": round(self.utility, _ROUND),
            "base_utility": None if self.base_utility is None else round(self.base_utility, _ROUND),
            "rank": self.rank,
            "target_id": self.target_id,
            "has_position": self.has_position,
            "outcome": self.outcome.value,
            "from_committed_intention": self.from_committed_intention,
            "land_price": round(self.land_price, _ROUND),
            "danger_price": round(self.danger_price, _ROUND),
        }


@dataclass(frozen=True)
class GoalChoiceRecord:
    """One goal competition: every candidate above zero in the competition's order, and the winner."""

    tick: int
    entity_id: int
    floor: float
    winner: Optional[GoalChoiceCandidate]
    candidates: Sequence[GoalChoiceCandidate]
    n_nonpositive_utility: int  # candidates scored 0 or less: counted, not listed
    schema_version: int = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        """JSON-ready form of the record."""
        return {
            "schema_version": self.schema_version,
            "tick": self.tick,
            "entity_id": self.entity_id,
            "floor": round(self.floor, _ROUND),
            "winner": None if self.winner is None else self.winner.to_dict(),
            "candidates": [c.to_dict() for c in self.candidates],
            "n_nonpositive_utility": self.n_nonpositive_utility,
        }


def _kind_text(kind: Any) -> str:
    return str(getattr(kind, "value", kind))


def _is_committed(score: Any) -> bool:
    metadata = getattr(score, "metadata", None) or {}
    return "committed_intention_id" in metadata


def _base_utilities(base_scores: Sequence[Any]) -> Dict[str, float]:
    """kind -> the scorer's own utility, only for kinds that appear exactly once (a 1:1 match); the injected committed-intention candidate is left out."""
    counts: Dict[str, int] = {}
    values: Dict[str, float] = {}
    for score in base_scores:
        if _is_committed(score):
            continue
        key = _kind_text(score.kind)
        counts[key] = counts.get(key, 0) + 1
        values[key] = score.utility
    return {key: values[key] for key, n in counts.items() if n == 1}


def _outcome(score: Any, winner: Any, floor: float, not_taken: NotTaken) -> GoalChoiceOutcome:
    if score is winner:
        return GoalChoiceOutcome.WINNER
    if score.floor_utility < floor:
        return GoalChoiceOutcome.BELOW_FLOOR
    if score.target_id is None and score.target_pos is None:
        return GoalChoiceOutcome.NO_TARGET
    if score in not_taken.served_by_current:
        return GoalChoiceOutcome.SERVED_BY_CURRENT
    if score in not_taken.no_free_place:
        return GoalChoiceOutcome.NO_FREE_PLACE
    return GoalChoiceOutcome.LOWER_RANK


def build_record(entity_id: int, tick: int, scores: Tuple[Sequence[Any], Sequence[Any]], winner: Optional[Any], not_taken: NotTaken = NotTaken()) -> GoalChoiceRecord:
    """Build the record from the competition's own lists (read only). ``scores`` is (base scores, final scores); the final scores must already be in the
    competition's sort order and ``winner`` one of its elements (or None). The floor is the competition's own ``TIER5_WINNER_UTILITY_FLOOR``."""
    base_scores, final_scores = scores
    floor = TIER5_WINNER_UTILITY_FLOOR
    base = _base_utilities(base_scores)
    candidates: List[GoalChoiceCandidate] = []
    winner_row: Optional[GoalChoiceCandidate] = None
    nonpositive = 0
    for rank, score in enumerate(final_scores, start=1):
        land_price = getattr(score, "land_price", 0.0)
        danger_price = getattr(score, "danger_price", 0.0)
        if score.utility <= 0 and not (land_price or danger_price):  # a goal its way priced to nothing stays listed, with its price
            nonpositive += 1
            continue
        committed = _is_committed(score)
        row = GoalChoiceCandidate(
            kind=_kind_text(score.kind),
            utility=score.utility,
            base_utility=None if committed else base.get(_kind_text(score.kind)),
            rank=rank,
            target_id=None if score.target_id is None else str(score.target_id),
            has_position=score.target_pos is not None,
            outcome=_outcome(score, winner, floor, not_taken),
            from_committed_intention=committed,
            land_price=land_price,
            danger_price=danger_price,
        )
        candidates.append(row)
        if row.outcome is GoalChoiceOutcome.WINNER:
            winner_row = row
    return GoalChoiceRecord(
        tick=tick,
        entity_id=entity_id,
        floor=floor,
        winner=winner_row,
        candidates=tuple(candidates),
        n_nonpositive_utility=nonpositive,
    )
