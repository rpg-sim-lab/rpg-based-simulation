"""The ApplyPath steps that write the clan and guild records (idea 40/M4; item 8 stage 8b and JOIN, ORG-05).

Pure functions from the prior records and the tick's typed updates to the new records. ApplyPath calls them and is the only writer.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, List, Mapping, Sequence

from src.core.guild_state import GuildClosedBy, GuildMembership, GuildState
from src.core.state import ClanState


def apply_clan_updates(prior_clans: Mapping[str, ClanState], clan_updates: Sequence[Any]) -> Dict[str, ClanState]:
    """The clan records after this tick's ClanUpdates."""
    new_clans = dict(prior_clans)
    for cu in clan_updates:
        if cu.is_noop():
            continue
        existing = new_clans.get(cu.clan_id)
        if existing is None:
            existing = ClanState(clan_id=cu.clan_id)
        new_members = (set(existing.member_entity_ids) | set(cu.member_entity_ids_add)) - set(cu.member_entity_ids_remove)
        new_leader = cu.leader_entity_id_set if cu.leader_entity_id_set is not None else existing.leader_entity_id
        new_dissolved = cu.dissolved_tick_set if cu.dissolved_tick_set is not None else existing.dissolved_tick
        new_reputation = max(0.0, min(2.0, existing.clan_reputation + cu.clan_reputation_delta))
        new_clans[cu.clan_id] = replace(existing,
            member_entity_ids=tuple(sorted(new_members)),
            leader_entity_id=new_leader,
            dissolved_tick=new_dissolved,
            clan_reputation=new_reputation,
        )
    return new_clans


def _open_record_index(records: List[GuildMembership], entity_id: int) -> Any:
    """The index of the person's open record, or None."""
    return next((i for i, m in enumerate(records) if m.entity_id == entity_id and m.is_open), None)


def _close_open_record(records: List[GuildMembership], entity_id: int, tick: int, closed_by: GuildClosedBy) -> None:
    """Close the person's open record in place; with none open this does nothing."""
    idx = _open_record_index(records, entity_id)
    if idx is not None:
        records[idx] = replace(records[idx], left_tick=tick, closed_by=closed_by)


def _apply_one_guild_update(guild: GuildState, gu: Any, dying: set) -> GuildState:
    """One guild's records after one GuildUpdate: joins, then leaves, then deaths, each in sorted entity id order."""
    records = list(guild.memberships)
    for eid in sorted(set(gu.join_entity_ids)):
        if eid not in dying and _open_record_index(records, eid) is None:
            records.append(GuildMembership(entity_id=eid, joined_tick=gu.tick))
    for eid in sorted(set(gu.leave_entity_ids)):
        _close_open_record(records, eid, gu.tick, GuildClosedBy.LEFT)
    for eid in sorted(set(gu.death_entity_ids)):
        _close_open_record(records, eid, gu.tick, GuildClosedBy.DEATH)
    return replace(guild, memberships=tuple(records))


def apply_guild_updates(prior_guilds: Mapping[str, GuildState], guild_updates: Sequence[Any]) -> Dict[str, GuildState]:
    """The guild records after this tick's GuildUpdates.

    A join is refused when the body dies this tick (it is in any update's death list) or already holds an open record in that guild (G3). A leave or a death closes the
    person's open record in that guild; with none open it does nothing. Records are closed, never deleted, so a later join is a new record.
    """
    guilds = dict(prior_guilds)
    staged = [gu for gu in guild_updates if not gu.is_noop()]
    dying = {eid for gu in staged for eid in gu.death_entity_ids}
    for gu in sorted(staged, key=lambda g: g.guild_id):
        guilds[gu.guild_id] = _apply_one_guild_update(guilds.get(gu.guild_id) or GuildState(guild_id=gu.guild_id), gu, dying)
    return guilds
