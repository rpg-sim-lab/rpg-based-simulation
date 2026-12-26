from __future__ import annotations
from typing import Dict
from src.core.state import LifeStage
from src.core.strategic import GoalKind

_STAGE_ORDINAL: Dict[LifeStage, int] = {
    LifeStage.CHILD: 0,
    LifeStage.ADULT: 1,
    LifeStage.ELDER: 2,
}


class LifeStageService:
    """Provides utility multipliers based on life stage."""

    @staticmethod
    def get_goal_multipliers(stage: LifeStage) -> Dict[GoalKind, float]:
        """
        Returns a map of GoalKind -> multiplier.
        Base multiplier is 1.0.
        How much a stage wants to start a fight is not here: ``engage_motive`` reads it from the decision settings.
        """
        multipliers = {
            LifeStage.CHILD: {
                GoalKind.ADVENTURE_ROUTE: 1.5,
                GoalKind.CURIOSITY: 1.5,
                GoalKind.SOCIAL: 1.2,
                GoalKind.HARVESTING: 0.5, # Children don't like work
                GoalKind.FATIGUE: 0.8     # High energy
            },
            LifeStage.ADULT: {
                # Neutral baseline
            },
            LifeStage.ELDER: {
                GoalKind.FATIGUE: 1.5,    # Elders need more rest
                GoalKind.SOCIAL: 1.3,     # Elders socialize more
                GoalKind.HARVESTING: 0.7  # Elders work less
            }
        }
        return multipliers.get(stage, {})

    @staticmethod
    def is_forward_transition(current: LifeStage, target: LifeStage) -> bool:
        """True only if target has a strictly higher ordinal than current -- enforces the
        monotonic forward-only rule (never demote), since every world-generated entity starts
        at age_ticks=0 with life_stage=ADULT already set as a construction default, not a
        literal newborn fact (src/core/builder.py's V2EntityBuilder.identity(), confirmed by
        direct read: life_stage defaults via IdentityComponent's own LifeStage.ADULT default,
        src/core/state.py, whenever the builder's life_stage= kwarg is left None)."""
        return _STAGE_ORDINAL[target] > _STAGE_ORDINAL[current]
