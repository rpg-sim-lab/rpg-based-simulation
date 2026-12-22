"""Guild API presenter: shapes ``AuthoritativeState.guilds`` into read models (item 8 stage 8b, ORG-05).

Architecture rule: MUST NOT mutate authoritative state and never returns the ``GuildState`` dataclass. Ids and ticks are presented as strings.
"""
from __future__ import annotations

from typing import List

from src.api.schemas import GuildMembershipView, GuildView
from src.core.state import AuthoritativeState, GuildMembership, GuildState


class GuildPresenter:
    """Shape the guilds of an AuthoritativeState into plain dicts, sorted by guild id."""

    @staticmethod
    def present_guilds(state: AuthoritativeState) -> List[GuildView]:
        """Every guild, sorted by guild id, each with its hall ids and its membership records (open and closed)."""
        return [GuildPresenter.present_guild(state.guilds[gid]) for gid in sorted(state.guilds)]

    @staticmethod
    def present_guild(guild: GuildState) -> GuildView:
        """One guild as a shaped view."""
        return {
            "guild_id": guild.guild_id,
            "name": guild.name,
            "building_ids": [str(b) for b in sorted(guild.building_ids)],
            "founded_tick": str(guild.founded_tick),
            "open_member_ids": [str(e) for e in guild.open_member_ids()],
            "memberships": [GuildPresenter._present_membership(m) for m in sorted(guild.memberships, key=lambda m: (m.entity_id, m.joined_tick))],
        }

    @staticmethod
    def _present_membership(record: GuildMembership) -> GuildMembershipView:
        """One membership record; closed_by is the enum's value."""
        return {
            "entity_id": str(record.entity_id),
            "joined_tick": str(record.joined_tick),
            "left_tick": None if record.left_tick is None else str(record.left_tick),
            "closed_by": None if record.closed_by is None else record.closed_by.value,
        }
