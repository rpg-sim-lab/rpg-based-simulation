"""GuildState and GuildMembership: the typed durable record behind item 8 stage 8b (ORG-05)."""
from __future__ import annotations

import pytest

from src.core.state import AuthoritativeState, GuildClosedBy, GuildMembership, GuildState, guild_memberships_of


def test_guild_state_round_trip():
    guild = GuildState(
        guild_id="guild_hall", name="Guild Hall", building_ids=(20003, 20001), founded_tick=0,
        memberships=(
            GuildMembership(entity_id=9, joined_tick=40, left_tick=60, closed_by=GuildClosedBy.LEFT),
            GuildMembership(entity_id=3, joined_tick=10),
        ),
    )
    canon = guild.to_canonical_dict()
    assert GuildState.from_dict(canon).to_canonical_dict() == canon, "the canonical form is a fixed point of from_dict"
    assert GuildState.from_dict(canon).memberships[1].closed_by is GuildClosedBy.LEFT
    assert canon["building_ids"] == [20001, 20003]
    assert [m["entity_id"] for m in canon["memberships"]] == [3, 9], "records are sorted in the digest"
    assert canon["memberships"][1]["closed_by"] == "LEFT"
    assert canon["memberships"][0]["left_tick"] is None


def test_state_carries_guilds_and_the_readonly_view_keeps_them():
    state = AuthoritativeState(tick=1, seed=1, guilds={"guild_hall": GuildState(guild_id="guild_hall")})
    assert "guild_hall" in state.to_readonly().guilds
    assert AuthoritativeState(tick=1, seed=1).guilds == {}


def test_two_guild_memberships_lookup_returns_both():
    guilds = {
        "b_guild": GuildState(guild_id="b_guild", memberships=(GuildMembership(entity_id=5, joined_tick=20),)),
        "a_guild": GuildState(guild_id="a_guild", memberships=(GuildMembership(entity_id=5, joined_tick=30), GuildMembership(entity_id=6, joined_tick=1))),
    }
    found = guild_memberships_of(guilds, 5)
    assert [gid for gid, _ in found] == ["a_guild", "b_guild"], "every membership, sorted by guild id, never the first match"
    assert guild_memberships_of(guilds, 99) == ()


def test_lookup_hides_closed_records_unless_asked():
    closed = GuildMembership(entity_id=5, joined_tick=1, left_tick=2, closed_by=GuildClosedBy.DEATH)
    guilds = {"g": GuildState(guild_id="g", memberships=(closed, GuildMembership(entity_id=5, joined_tick=9)))}
    assert len(guild_memberships_of(guilds, 5)) == 1
    assert len(guild_memberships_of(guilds, 5, open_only=False)) == 2


def test_records_are_frozen():
    with pytest.raises(Exception):
        GuildMembership(entity_id=1, joined_tick=1).joined_tick = 2  # type: ignore[misc]
