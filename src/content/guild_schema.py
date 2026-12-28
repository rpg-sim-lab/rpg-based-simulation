"""Schemas for the guild's catalog families: its settings record and the quests it can post."""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import Field, model_validator

from src.content.schema import CatalogBaseDefinition


class GuildSettingsDefinition(CatalogBaseDefinition):
    """Schema for the guild goals' tuning values (item 8 JOIN; ORG-05): a one-record family like `blocker_settings`, so the values are part of the catalog fingerprint.
    That the join is above the quest bid base is checked when a catalog is installed, by `src.content.guild_affinity.guild_settings`, which names the file and both values."""
    join_utility: float = Field(..., gt=0.0, description="Goal utility of walking to the hall to join: a quiet-hour want, above the quest bid base")
    join_reach: float = Field(..., ge=0.0, description="Walking distance to the hall within which a body has arrived")
    quest_reward_xp: int = Field(..., ge=0, strict=True, description="Experience a guild quest pays, the same for every quest and level")
    quest_hold_max: int = Field(..., ge=1, strict=True, description="Live quests a body may hold at once")
    explore_min_distance: float = Field(..., gt=0.0, description="Nearest an explore target is drawn, in tiles from the body")
    explore_max_distance: float = Field(..., gt=0.0, description="Farthest an explore target is drawn, in tiles from the body")
    explore_target_snap_tiles: int = Field(..., ge=0, strict=True, description="How far an explore target may move to an open tile; past it the quest is not offered")
    quest_pressure_weight_scale: float = Field(..., ge=0.0, description="Largest extra draw weight region pressure gives a quest kind it drives")
    quest_bid_base: float = Field(..., gt=0.0, description="Goal utility of a quest before its value and penalties; also the bid of a hall visit for leads alone")
    quest_bid_per_value: float = Field(..., ge=0.0, description="Utility added at value 1")
    quest_bid_cap: float = Field(..., gt=0.0, description="Largest quest bid")
    quest_bid_penalty: float = Field(..., ge=0.0, description="Utility taken per unit of risk plus distance")
    quest_far_tiles: float = Field(..., gt=0.0, description="Distance at which the distance penalty is largest")
    quest_far_weight: float = Field(..., ge=0.0, description="Distance term at or past quest_far_tiles")
    quest_risk_weight: float = Field(..., ge=0.0, description="Risk term at the highest believed danger")
    quest_expiry_ticks: int = Field(..., ge=1, strict=True, description="Ticks after it was taken at which an unfinished quest ends")

    @model_validator(mode="after")
    def _explore_range_is_ordered(self) -> "GuildSettingsDefinition":
        if self.explore_min_distance > self.explore_max_distance:
            raise ValueError(f"explore_min_distance {self.explore_min_distance} is above explore_max_distance {self.explore_max_distance}")
        return self


class QuestTemplateDefinition(CatalogBaseDefinition):
    """Schema for one quest a guild can post. File order is the draw order."""
    quest_kind: Literal["HUNT", "GATHER", "EXPLORE", "LIBERATE", "BOUNTY", "ESCORT"]
    min_level: int = Field(..., ge=1, strict=True)
    max_level: int = Field(..., ge=1, strict=True)
    base_goal: float = Field(..., gt=0.0, description="Goal value at min_level")
    base_gold: int = Field(..., ge=0, strict=True, description="Coin paid at min_level, from the posting hall's holder")
    items: List[str] = Field(default_factory=list)
    target_kind: Optional[str] = Field(None, description="HUNT: the species a kill must be of; a HUNT with none is not offered")

    @model_validator(mode="after")
    def _level_band_is_ordered(self) -> "QuestTemplateDefinition":
        if self.min_level > self.max_level:
            raise ValueError(f"min_level {self.min_level} is above max_level {self.max_level}")
        return self
