"""Scorer for walking to a guild hall to join it (item 8 JOIN; ORG-05)."""
from __future__ import annotations

from src.ai.goals.base import GoalScore, GoalScorer
from src.content.guild_affinity import guild_affinity_of
from src.core.state import AuthoritativeState, EntityState, guild_memberships_of
from src.core.strategic import GoalKind
from src.engine.spatial_query import SpatialQueryService

# A moderate, non-urgent want, level with GuildNeedScorer's visit: a body's hunger, rest and danger all outscore it, so joining happens in a quiet hour.
_JOIN_UTILITY = 25.0


class GuildJoinScorer(GoalScorer):
    """Scores walking to the guild hall the subject's occupation declares, to join it (item 8 JOIN; ORG-05; owner Q1 = A).

    The want comes from the declared ``guild_affinity`` on the occupation's role in the catalog, never from an occupation or role id in code. It reads no feature flag: it is
    not the quest visit (GuildNeedScorer, flagged, town_hall). It targets the nearest hall of the declared kind, and scores 0 for a world with no guild, for a subject whose
    occupation declares none, for one that already holds an open record in that guild, and when no such hall stands. Read-only.
    """

    def score(self, entity: EntityState, state: AuthoritativeState) -> GoalScore:
        """The join want for this subject, or 0 when the world, occupation or an open record rules it out."""
        none = GoalScore(kind=GoalKind.GUILD_JOIN, utility=0.0)
        if not state.guilds:
            return none
        guild_id = guild_affinity_of(entity.identity.occupation)
        if guild_id is None or guild_id not in state.guilds:
            return none
        if any(gid == guild_id for gid, _ in guild_memberships_of(state.guilds, entity.id)):
            return none
        hall = SpatialQueryService.nearest_building(state, entity.navigation.position, guild_id)
        if hall is None:
            return none
        return GoalScore(kind=GoalKind.GUILD_JOIN, utility=_JOIN_UTILITY, target_id=str(hall.id), target_pos=hall.position)
