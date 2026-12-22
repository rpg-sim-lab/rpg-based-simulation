"""The guild an occupation is drawn to, declared in the role catalog (item 8 JOIN, owner Q1 = A; ORG-05).

Read from the WARMED catalog. Callers pass an occupation label and get the hall id the catalog declares for it, or None: no occupation or role id is ever matched in code.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog

GUILD_SETTINGS_FILE = "data/content/strategy/guild_settings.yaml"


class GuildSettingsError(ValueError):
    """The catalog has no valid guild settings record; the message names the file."""


@dataclass(frozen=True, slots=True)
class GuildSettings:
    """The join's tuning values (data/content/strategy/guild_settings.yaml)."""
    join_utility: float
    join_reach: float


def guild_settings(catalog: Optional[Any] = None) -> GuildSettings:
    """The join's tuning values from ``catalog`` (default: the warmed catalog); no code default."""
    record = getattr(warmed_catalog() if catalog is None else catalog, "guild_settings", {}).get("guild_settings")
    if record is None:
        raise GuildSettingsError(f"{GUILD_SETTINGS_FILE}: no record with id 'guild_settings'; the catalog did not load it or it failed its schema")
    return GuildSettings(float(record.join_utility), float(record.join_reach))


def guild_affinity_of(occupation: Optional[str], catalog: Optional[Any] = None) -> Optional[str]:
    """The guild hall catalog id the occupation declares (``guild_affinity`` on its role), or None when it declares none or the catalog has no such role."""
    if not occupation:
        return None
    role = (warmed_catalog() if catalog is None else catalog).roles.get(occupation)
    return None if role is None else role.guild_affinity
