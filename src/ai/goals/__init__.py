from src.core.strategic import GoalKind
from src.ai.goals.base import GoalRegistry
from src.ai.goals.escalation import escalated_need_wins  # noqa: F401  (re-exported for the strategic capacity gate)
from src.ai.goals.adventure_scorer import AdventureGoalScorer
from src.ai.goals.guild_join_scorer import GuildJoinScorer
from src.ai.goals.social_contract_scorer import SocialContractGoalScorer
from src.ai.goals.occupation_change_scorer import OccupationChangeGoalScorer
from src.ai.goals.own_land_scorer import OwnLandScorer
from src.ai.goals.curiosity_scorer import CuriosityScorer
from src.ai.goals.agreed_task import AgreedTaskScorer
from src.ai.goals.gear_scorer import GearScorer
from src.ai.goals.quest_scorer import QuestGoalScorer
from src.ai.goals.leave_land_scorer import LeaveLandScorer
from src.ai.goals.strength_scorer import StrengthScorer
from src.ai.goals.scorers import (
    HarvestScorer, SleepScorer, EatScorer, SocialScorer, TownScorer,
    CombatEngageScorer, CombatRetreatScorer, RecoverScorer, ResolveBlockerScorer,
    GuildNeedScorer
)

# Register built-in scorers
GoalRegistry.register(GoalKind.HARVESTING, HarvestScorer())
GoalRegistry.register(GoalKind.FATIGUE, SleepScorer())
GoalRegistry.register(GoalKind.HUNGER, EatScorer())
GoalRegistry.register(GoalKind.SOCIAL, SocialScorer())
GoalRegistry.register(GoalKind.TOWN_RETURN, TownScorer())
GoalRegistry.register(GoalKind.COMBAT_ENGAGE, CombatEngageScorer())
GoalRegistry.register(GoalKind.COMBAT_RETREAT, CombatRetreatScorer())
GoalRegistry.register(GoalKind.RECOVER, RecoverScorer())
GoalRegistry.register(GoalKind.RESOLVE_BLOCKER, ResolveBlockerScorer())
GoalRegistry.register(GoalKind.GUILD, GuildNeedScorer())
GoalRegistry.register(GoalKind.GUILD_JOIN, GuildJoinScorer())
GoalRegistry.register(GoalKind.ADVENTURE_ROUTE, AdventureGoalScorer())
GoalRegistry.register(GoalKind.SOCIAL_CONTRACT, SocialContractGoalScorer())
GoalRegistry.register(GoalKind.OCCUPATION_CHANGE, OccupationChangeGoalScorer())
GoalRegistry.register(GoalKind.OWN_LAND, OwnLandScorer())
GoalRegistry.register(GoalKind.CURIOSITY, CuriosityScorer())
GoalRegistry.register(GoalKind.QUEST, QuestGoalScorer())
GoalRegistry.register(GoalKind.AGREED_TASK, AgreedTaskScorer())
GoalRegistry.register(GoalKind.GEAR, GearScorer())
GoalRegistry.register(GoalKind.STRENGTH, StrengthScorer())
GoalRegistry.register(GoalKind.LEAVE_LAND, LeaveLandScorer())
