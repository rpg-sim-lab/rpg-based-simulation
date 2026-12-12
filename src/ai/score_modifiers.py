# Compliance IDs: COMB-093, COMB-094, COMB-095, COMB-096, COMB-097, COMB-098, COMB-099
from __future__ import annotations
from dataclasses import replace
from typing import Dict, List
from src.ai.goals.base import GoalScore
from src.content.activity_settings import activity_settings
from src.core.activity import TICKS_PER_HOUR, time_factor
from src.core.species import species_of
from src.engine.behavior_consumers import get_kind_properties
from src.core.state import EntityState, AuthoritativeState
from src.ai.personality import PersonalityService
from src.ai.life_stage import LifeStageService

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
        modified_scores = []
        
        # 1. Get modifiers from services
        personality_mods = PersonalityService.get_goal_modifiers(entity.identity.personality)
        life_stage_mults = LifeStageService.get_goal_multipliers(entity.identity.life_stage)
        boredom = entity.strategic.boredom
        
        from src.systems.learning import StrategicLearningService
        tp_biases = StrategicLearningService.get_goal_biases(entity.strategic.turning_points) if entity.strategic.turning_points else {}
        
        time_factors = ScoreModifierSystem._time_factors(entity, state, scores)

        def _modified(score: GoalScore, utility: float) -> float:
            floor_of = utility
            # 1. Personality Bias: base * (1.0 + bias)
            utility *= (1.0 + personality_mods.get(score.kind, 0.0))

            # 2. Life Stage Multiplier
            utility *= life_stage_mults.get(score.kind, 1.0)

            # 3. Boredom Tax: utility - boredom
            boredom_score = boredom.get(score.kind, 0.0)
            if boredom_score > 0.0:
                utility -= (boredom_score * 0.5)

            # 4. Strategic Learning Bias: utility + tp_bias
            if tp_biases:
                utility += tp_biases.get(score.kind, 0.0)

            # 5. Blocker Suppression (Phase 6)
            if entity.strategic.blockers:
                for blocker in entity.strategic.blockers.values():
                    if not blocker.resolved and blocker.subject == score.kind:
                        utility *= (1.0 - blocker.severity)
                    elif not blocker.resolved and blocker.kind == "access" and score.target_id == blocker.subject:
                        utility *= 0.1

            # Ensure utility doesn't go below absolute minimum for critical needs
            if score.kind in ("fatigue", "hunger"):
                return max(utility, floor_of * 0.2)  # Needs always have some floor
            return max(0.0, utility)

        for score in scores:
            factor = time_factors.get(score.kind, 1.0)
            # replace(), not a field-by-field rebuild: a rebuild silently dropped target_entity_id.
            if factor == 1.0:
                modified_scores.append(replace(score, utility=_modified(score, score.utility), unfactored_utility=None))
                continue
            # Time of day turns down the base score only, before every other modifier; a pressing need's addition is never reduced.
            factored = (score.utility - score.escalation) * factor + score.escalation
            modified_scores.append(replace(score, utility=_modified(score, factored), unfactored_utility=_modified(score, score.utility)))

        return modified_scores

    @staticmethod
    def _time_factors(entity: EntityState, state: AuthoritativeState, scores: List[GoalScore]) -> Dict[str, float]:
        """The time-of-day multiplier of each goal kind for this body (`src.core.activity`); empty for a kind with no declared rhythm."""
        species, _ = get_kind_properties(species_of(entity))
        if species is None or species.rhythm_strength <= 0.0:
            return {}
        settings = activity_settings()
        peak_tick = species.active_peak_hour * TICKS_PER_HOUR
        return {
            score.kind: time_factor(state.world_time, peak_tick, species.rhythm_strength, *settings.goals[score.kind], settings.twilight_ticks)
            for score in scores if score.kind in settings.goals
        }
