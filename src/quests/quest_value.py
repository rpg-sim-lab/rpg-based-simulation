"""What a quest is worth to a body, as a goal utility. Plain numbers in, one number out; the numbers of the form are guild settings."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.content.guild_affinity import GuildSettings


def quest_bid(xp: int, xp_needed: int, gold: float, reserve: float, coin_want: float, danger: float, tiles: float, settings: "GuildSettings") -> float:
    """``min(cap, base + per_value x value - penalty x (risk + distance))``: value is the better of the XP share of the next level and the wanted coin the pay covers."""
    xp_share = min(1.0, xp / xp_needed) if xp_needed > 0 else 0.0
    coin_share = coin_want * (min(1.0, gold / reserve) if reserve > 0.0 else 0.0)
    risk = settings.quest_risk_weight * danger
    distance = settings.quest_far_weight * min(1.0, tiles / settings.quest_far_tiles)
    return min(settings.quest_bid_cap, settings.quest_bid_base + settings.quest_bid_per_value * max(xp_share, coin_share) - settings.quest_bid_penalty * (risk + distance))
