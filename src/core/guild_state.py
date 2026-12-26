"""Guild membership records: the durable state behind item 8 stage 8b and JOIN (ORG-05).

Kept beside ``state.py`` (which re-exports these names) so the world-state module does not grow past its length ceiling.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Tuple


class GuildClosedBy(str, Enum):
    """How a guild membership record ended (item 8 stage 8b). DISSOLVED is reserved: nothing dissolves a guild yet."""
    LEFT = "LEFT"
    DEATH = "DEATH"
    DISSOLVED = "DISSOLVED"


@dataclass(frozen=True, slots=True)
class GuildMembership:
    """One person's stay in one guild: opened by a join at the hall, closed by a leave or by death (never deleted, so a later join is a new record)."""
    entity_id: int
    joined_tick: int
    left_tick: Optional[int] = None
    closed_by: Optional[GuildClosedBy] = None

    @property
    def is_open(self) -> bool:
        """True while the person has not left and has not died."""
        return self.left_tick is None

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The record as a plain dict for the digest."""
        return {
            "entity_id": self.entity_id,
            "joined_tick": self.joined_tick,
            "left_tick": self.left_tick,
            "closed_by": None if self.closed_by is None else self.closed_by.value,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "GuildMembership":
        """Rebuild one record from its canonical dict."""
        ended = d.get("closed_by")
        return cls(
            entity_id=int(d["entity_id"]),
            joined_tick=int(d["joined_tick"]),
            left_tick=d.get("left_tick"),
            closed_by=None if ended is None else GuildClosedBy(ended),
        )


@dataclass(frozen=True, slots=True)
class GuildState:
    """Authoritative durable state for a guild: its hall and every membership record it ever held (item 8 stage 8b; ORG-05).

    Written only by ApplyPath from a typed GuildUpdate. Membership gives nothing (owner ruling Q3): no field here is read for a privilege.
    """
    guild_id: str
    name: str = ""
    building_ids: Tuple[int, ...] = ()
    memberships: Tuple[GuildMembership, ...] = ()
    founded_tick: int = 0
    _canonical_cache: Any = field(default=None, init=False, repr=False, compare=False)

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The guild as a plain dict for the digest: hall ids and records sorted."""
        cached: Optional[Dict[str, Any]] = self._canonical_cache
        if cached is not None:
            return cached
        res: Dict[str, Any] = {
            "guild_id": self.guild_id,
            "name": self.name,
            "building_ids": sorted(self.building_ids),
            "memberships": [m.to_canonical_dict() for m in sorted(self.memberships, key=lambda m: (m.entity_id, m.joined_tick))],
            "founded_tick": self.founded_tick,
        }
        object.__setattr__(self, "_canonical_cache", res)
        return res

    @classmethod
    def from_dict(cls, d: dict) -> "GuildState":
        """Rebuild one guild from its canonical dict."""
        return cls(
            guild_id=d["guild_id"],
            name=d.get("name", ""),
            building_ids=tuple(d.get("building_ids", [])),
            memberships=tuple(GuildMembership.from_dict(m) for m in d.get("memberships", [])),
            founded_tick=int(d.get("founded_tick", 0)),
        )

    def open_member_ids(self) -> Tuple[int, ...]:
        """The people with an open record here, sorted."""
        return tuple(sorted(m.entity_id for m in self.memberships if m.is_open))


def guild_memberships_of(guilds: Mapping[str, GuildState], entity_id: int, *, open_only: bool = True) -> Tuple[Tuple[str, GuildMembership], ...]:
    """Every membership of one person, sorted by guild id then joined tick (ruling (c), #634 7738824590): all of them, never the first match."""
    found = [(gid, m) for gid, g in guilds.items() for m in g.memberships if m.entity_id == entity_id and (m.is_open or not open_only)]
    return tuple(sorted(found, key=lambda gm: (gm[0], gm[1].joined_tick)))


def is_guild_hall(state: Any, building: Any) -> bool:
    """True when `building` is a hall of the guild its kind names. It says nothing about who is a member."""
    guild = state.guilds.get(building.kind)
    return guild is not None and building.id in guild.building_ids
