"""GuildPresenter shapes the guild record for reads: ids, ticks and closed_by are strings, never the dataclass (item 8 stage 8b)."""
from __future__ import annotations

from src.api.presenters.guilds import GuildPresenter
from src.core.state import AuthoritativeState, GuildClosedBy, GuildMembership, GuildState


def _state() -> AuthoritativeState:
    guilds = {
        "guild_hall": GuildState(
            guild_id="guild_hall", name="Guild Hall", building_ids=(20004, 20001), founded_tick=0,
            memberships=(
                GuildMembership(entity_id=9, joined_tick=40, left_tick=60, closed_by=GuildClosedBy.DEATH),
                GuildMembership(entity_id=3, joined_tick=10),
            ),
        ),
    }
    return AuthoritativeState(tick=70, seed=1, guilds=guilds)


def test_guild_view_is_shaped():
    [view] = GuildPresenter.present_guilds(_state())
    assert view == {
        "guild_id": "guild_hall", "name": "Guild Hall", "building_ids": ["20001", "20004"], "founded_tick": "0", "open_member_ids": ["3"],
        "memberships": [
            {"entity_id": "3", "joined_tick": "10", "left_tick": None, "closed_by": None},
            {"entity_id": "9", "joined_tick": "40", "left_tick": "60", "closed_by": "DEATH"},
        ],
    }
    assert type(view) is dict, "a plain dict, never the GuildState dataclass"


def test_a_world_without_a_guild_presents_an_empty_list_and_reads_do_not_mutate():
    state = _state()
    before = state.fingerprint()
    GuildPresenter.present_guilds(state)
    assert state.fingerprint() == before
    assert GuildPresenter.present_guilds(AuthoritativeState(tick=1, seed=1)) == []
