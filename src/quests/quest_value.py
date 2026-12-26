"""What a quest is worth to a body, as a goal utility. Plain numbers in, one number out; the numbers of the form are guild settings."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.content.guild_affinity import GuildSettings


@dataclass(frozen=True, slots=True)
class QuestTerms:
    """One quest as one body sees it: the pay, the XP to its next level, the coin it wants to hold, the believed danger (0 to 1) and the tiles to walk."""
    xp: int
    xp_needed: int
    gold: float
    reserve: float
    coin_want: float
    danger: float
    tiles: float


def quest_bid(terms: QuestTerms, settings: "GuildSettings") -> float:
    """``min(cap, base + per_value x value - penalty x (risk + distance))``: value is the better of the XP share of the next level and the wanted coin the pay covers."""
    xp_share = min(1.0, terms.xp / terms.xp_needed) if terms.xp_needed > 0 else 0.0
    coin_share = terms.coin_want * (min(1.0, terms.gold / terms.reserve) if terms.reserve > 0.0 else 0.0)
    risk = settings.quest_risk_weight * terms.danger
    distance = settings.quest_far_weight * min(1.0, terms.tiles / settings.quest_far_tiles)
    return min(settings.quest_bid_cap, settings.quest_bid_base + settings.quest_bid_per_value * max(xp_share, coin_share) - settings.quest_bid_penalty * (risk + distance))
