"""The guild an occupation is drawn to, declared in the role catalog (item 8 JOIN, owner Q1 = A; ORG-05).

Read from the WARMED catalog. Callers pass an occupation label and get the hall id the catalog declares for it, or None: no occupation or role id is ever matched in code.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog

GUILD_SETTINGS_FILE = "data/content/strategy/guild_settings.yaml"
GUILD_SETTINGS_ID = "guild_settings"


class GuildSettingsError(ValueError):
    """The catalog has no valid guild settings record, or its join is not above its visit; the message names the file."""


@dataclass(frozen=True, slots=True)
class GuildSettings:
    """The guild goals' tuning values (data/content/strategy/guild_settings.yaml)."""
    join_utility: float
    visit_utility: float
    join_reach: float
    quest_reward_xp: int
    quest_hold_max: int
    explore_min_distance: float
    explore_max_distance: float
    explore_target_snap_tiles: int
    quest_pressure_weight_scale: float


def guild_settings(catalog: Optional[Any] = None) -> GuildSettings:
    """The guild goals' tuning values from ``catalog`` (default: the warmed catalog); no code default.

    Raises ``GuildSettingsError`` when the record is absent or its join is not above its visit: on a tie the goal kind's name would pick the visit, and the body would never join.
    ``src.engine.behavior_consumers`` calls this when a catalog is installed, and a catalog with a bad pair is not installed (what a kernel then does: ``configure_behavior_consumers``)."""
    record = getattr(warmed_catalog() if catalog is None else catalog, "guild_settings", {}).get(GUILD_SETTINGS_ID)
    if record is None:
        raise GuildSettingsError(f"{GUILD_SETTINGS_FILE}: no record with id {GUILD_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    if record.join_utility <= record.visit_utility:
        raise GuildSettingsError(f"{GUILD_SETTINGS_FILE}: join_utility {record.join_utility} must be above visit_utility {record.visit_utility}, or a body drawn to a guild keeps visiting and never joins")
    return GuildSettings(float(record.join_utility), float(record.visit_utility), float(record.join_reach), record.quest_reward_xp, record.quest_hold_max,
                         float(record.explore_min_distance), float(record.explore_max_distance), record.explore_target_snap_tiles, float(record.quest_pressure_weight_scale))


def guild_affinity_of(occupation: Optional[str], catalog: Optional[Any] = None) -> Optional[str]:
    """The guild hall catalog id the occupation declares (``guild_affinity`` on its role), or None when it declares none or the catalog has no such role."""
    if not occupation:
        return None
    role = (warmed_catalog() if catalog is None else catalog).roles.get(occupation)
    return None if role is None else role.guild_affinity
