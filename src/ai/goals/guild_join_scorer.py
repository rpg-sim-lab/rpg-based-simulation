"""Scorer for walking to a guild hall to join it (item 8 JOIN; ORG-05)."""
from __future__ import annotations

from src.ai.goals.base import GoalScore, GoalScorer
from src.content.guild_affinity import guild_affinity_of, guild_settings
from src.core.cognition import RefusalPurpose
from src.core.navigation_purpose import OBJECTIVE_WALK_MODES
from src.core.state import AuthoritativeState, EntityState, guild_memberships_of
from src.core.strategic import GoalKind
from src.engine.known_places import known_building_of_kind
from src.engine.serves import sign_serves
from src.strategy.destination_suppression import given_up


class GuildJoinScorer(GoalScorer):
    """Scores walking to the guild hall the subject's occupation declares, to join it (item 8 JOIN; ORG-05; owner Q1 = A).

    The want comes from the declared ``guild_affinity`` on the occupation's role in the catalog, never from an occupation or role id in code. It reads no feature flag: it is
    not the quest visit (GuildNeedScorer, flagged, town_hall). It targets the nearest hall of the declared kind the subject remembers (at the remembered position), and scores 0 for a world with no
    guild, for a subject whose occupation declares none, for one that already holds an open record in that guild, and when it knows no such hall that serves it and was not refused for
    membership within the recheck window. Read-only.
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
        hall = known_building_of_kind(state, entity, guild_id, RefusalPurpose.MEMBERSHIP, reachable=lambda place: sign_serves(entity, place.seen_state)
                                      and not given_up(entity, place.position, state.tick, GoalKind.GUILD_JOIN, OBJECTIVE_WALK_MODES))
        if hall is None:
            return none
        return GoalScore(kind=GoalKind.GUILD_JOIN, utility=guild_settings().join_utility, target_id=hall.place_id.partition(":")[2], target_pos=hall.position)
