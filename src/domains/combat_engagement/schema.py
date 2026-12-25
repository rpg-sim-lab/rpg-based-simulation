"""
src/domains/combat_engagement/schema.py
───────────────────────────────────────────────────────────────────────────────
Phase 4 — Combat Engagement schemas.
Frozen, immutable dataclasses.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional, Tuple


class PowerBasis(str, Enum):
    """What the other body's band was read from."""

    OBSERVED = "observed"
    FOUGHT = "fought"
    KIND_BELIEF = "kind_belief"


@dataclass(frozen=True, slots=True)
class PowerJudgement:
    """One "can I win?" judgement: the two bands, the verdict, and the inputs they were computed from."""

    perceived_band: int
    own_band: int
    can_overcome: bool
    basis: PowerBasis
    confidence: float
    base_band: int = 0
    condition_delta: int = 0
    company_count: int = 0  # counted only up to the data's company_min_bodies
    own_base_band: int = 0
    own_condition_delta: int = 0
    own_power: float = 0.0  # the observer's own true power, the one scale a posture reads its opponent on
    own_company_count: int = 0  # the observer's own companions, counted only up to the data's company_min_bodies
    own_company_delta: int = 0  # the bands those companions add to the own band


class CombatPosture(str, Enum):
    """Subjective pre-combat and tactical combat postures."""
    IGNORE = "ignore"
    WATCH = "watch"
    AVOID = "avoid"
    PROBE = "probe"
    THREATEN = "threaten"
    ENGAGE = "engage"
    SKIRMISH = "skirmish"
    CALL_HELP = "call_help"
    RETREAT = "retreat"
    PANIC_FLEE = "panic_flee"
    GUARD_ALLY = "guard_ally"
    VENGEANCE_ENGAGE = "vengeance_engage"


@dataclass(frozen=True, slots=True)
class PerceivedOpponentEstimate:
    """
    Subjective opponent estimate.
    
    Fields:
        target_id:          The perceived target's ID
        estimated_power:    Subjective target combat power estimate (e.g. 10.0 to 100.0+)
        uncertainty:        Perceived unknown factors percentage (0.0 to 1.0)
        confidence:         Subjective assessment confidence (0.0 to 1.0)
        visible_signals:    Tuple of visible cues (e.g. "better_weapon", "wounded")
        unknown_factors:    Tuple of unknown aspects
        memory_used:        Prior remembered encounters
    """
    target_id: int
    estimated_power: float
    uncertainty: float
    confidence: float
    visible_signals: Tuple[str, ...] = field(default_factory=tuple)
    unknown_factors: Tuple[str, ...] = field(default_factory=tuple)
    memory_used: Tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class SelfCombatEstimate:
    """
    Derived subjective actor combat capability estimate.
    """
    actor_id: int
    confidence: float
    constraints: Tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class EngagementRiskEvaluation:
    """
    Subjective risk-benefit evaluation profile.
    """
    win_confidence: float
    death_risk: float
    uncertainty_penalty: float
    objective_value: float
    personality_bias: float
    emotional_bias: float
    risk_score: float
    value_score: float
    acceptable: bool
    reasons: Tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class OpponentModel:
    """
    Persistent model representing remembered combat info for identical subjects.

    `salience` (TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER) drives eviction from the bounded
    per-observer collection this model is stored in (`CognitionModel.memory.combat.opponent_stats`)
    -- lowest-salience entry evicted when full, never oldest-first. Rises with the magnitude of
    surprise (how wrong the prior estimate turned out to be, once corrected) and with outcome
    severity (a near-death encounter is more salient than a routine win) -- see
    `docs/mechanics/04_strategic_cognition.md` Sec 13.6.
    """
    subject_key: str  # e.g. "entity.42", "enemy_type.wolf"
    estimated_power: float
    uncertainty: float
    confidence: float
    known_skill_ids: Tuple[str, ...] = field(default_factory=tuple)
    outcomes: Tuple[str, ...] = field(default_factory=tuple)
    last_updated_tick: int = 0
    salience: float = 0.0


@dataclass(frozen=True, slots=True)
class CombatEngagementDecisionResult:
    """
    Final decision output.
    """
    actor_id: int
    target_id: int
    posture: CombatPosture
    risk_evaluation: EngagementRiskEvaluation
    opponent_estimate: PerceivedOpponentEstimate
    self_estimate: SelfCombatEstimate
    reason: Optional[str] = None
    trace: Dict[str, Any] = field(default_factory=dict)
