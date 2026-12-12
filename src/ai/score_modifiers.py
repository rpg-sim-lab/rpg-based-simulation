# Compliance IDs: COMB-093, COMB-094, COMB-095, COMB-096, COMB-097, COMB-098, COMB-099
from __future__ import annotations
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Mapping
from src.ai.goals.base import GoalScore
from src.content.activity_settings import activity_settings
from src.core.activity import TICKS_PER_HOUR, Rhythm, time_factor
from src.core.species import species_of
from src.engine.behavior_consumers import get_kind_properties
from src.core.state import EntityState, AuthoritativeState
from src.ai.personality import PersonalityService
from src.ai.life_stage import LifeStageService

@dataclass(frozen=True, slots=True)
class _Modifiers:
    """What the modifier chain reads off one body, fetched once per decision."""
    personality: Mapping[Any, float]
    life_stage: Mapping[Any, float]
    boredom: Mapping[Any, float]
    turning_points: Mapping[Any, float]
    blockers: Mapping[str, Any]


class ScoreModifierSystem:
    """Orchestrates all goal utility modifiers."""

    @staticmethod
    def apply_modifiers(
        entity: EntityState, 
        state: AuthoritativeState, 
        scores: List[GoalScore]
    ) -> List[GoalScore]:
        """
        Applies personality, life stage, and boredom modifiers to goal scores.
        """
        # 1. Get modifiers from services
        from src.systems.learning import StrategicLearningService
        turning_points = entity.strategic.turning_points
        mods = _Modifiers(
            personality=PersonalityService.get_goal_modifiers(entity.identity.personality),
            life_stage=LifeStageService.get_goal_multipliers(entity.identity.life_stage),
            boredom=entity.strategic.boredom,
            turning_points=StrategicLearningService.get_goal_biases(turning_points) if turning_points else {},
            blockers=entity.strategic.blockers,
        )
        factors = ScoreModifierSystem._time_factors(entity, state, scores)
        return [ScoreModifierSystem._modified_score(score, factors.get(score.kind, 1.0), mods) for score in scores]

    @staticmethod
    def _modified_score(score: GoalScore, factor: float, mods: _Modifiers) -> GoalScore:
        """One score after the time of day and the modifier chain."""
        chain = ScoreModifierSystem._apply_chain
        # replace(), not a field-by-field rebuild: a rebuild silently dropped target_entity_id.
        if factor == 1.0:
            return replace(score, utility=chain(score, score.utility, mods), unfactored_utility=None)
        # Time of day turns down the base score only, before every other modifier; a pressing need's addition is never reduced.
        factored = (score.utility - score.escalation) * factor + score.escalation
        return replace(score, utility=chain(score, factored, mods), unfactored_utility=chain(score, score.utility, mods))

    @staticmethod
    def _apply_chain(score: GoalScore, utility: float, mods: _Modifiers) -> float:
        """Every modifier after the time of day, applied to `utility`."""
        floor_of = utility
        # 1. Personality Bias: base * (1.0 + bias)
        utility *= (1.0 + mods.personality.get(score.kind, 0.0))

        # 2. Life Stage Multiplier
        utility *= mods.life_stage.get(score.kind, 1.0)

        # 3. Boredom Tax: utility - boredom
        boredom_score = mods.boredom.get(score.kind, 0.0)
        if boredom_score > 0.0:
            utility -= (boredom_score * 0.5)

        # 4. Strategic Learning Bias: utility + tp_bias
        if mods.turning_points:
            utility += mods.turning_points.get(score.kind, 0.0)

        # 5. Blocker Suppression (Phase 6)
        utility = ScoreModifierSystem._suppressed(score, utility, mods.blockers)

        # Ensure utility doesn't go below absolute minimum for critical needs
        if score.kind in ("fatigue", "hunger"):
            return max(utility, floor_of * 0.2)  # Needs always have some floor
        return max(0.0, utility)

    @staticmethod
    def _suppressed(score: GoalScore, utility: float, blockers: Mapping[str, Any]) -> float:
        """`utility` after every unresolved blocker on this goal or its target."""
        for blocker in blockers.values():
            if not blocker.resolved and blocker.subject == score.kind:
                utility *= (1.0 - blocker.severity)
            elif not blocker.resolved and blocker.kind == "access" and score.target_id == blocker.subject:
                utility *= 0.1
        return utility

    @staticmethod
    def _time_factors(entity: EntityState, state: AuthoritativeState, scores: List[GoalScore]) -> Dict[str, float]:
        """The time-of-day multiplier of each goal kind for this body (`src.core.activity`); empty for a kind with no declared rhythm."""
        species, _ = get_kind_properties(species_of(entity))
        if species is None or species.rhythm_strength <= 0.0:
            return {}
        settings = activity_settings()
        peak_tick = species.active_peak_hour * TICKS_PER_HOUR
        return {
            score.kind: time_factor(state.world_time, peak_tick, Rhythm(species.rhythm_strength, *settings.goals[score.kind]), settings.twilight_ticks)
            for score in scores if score.kind in settings.goals
        }
