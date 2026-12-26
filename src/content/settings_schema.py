"""Schemas of one-record settings families, beside ``src.content.schema`` (which is at its module length limit)."""
from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from src.content.schema import CatalogBaseDefinition


class UpkeepSettingsDefinition(CatalogBaseDefinition):
    """Schema for the period of a town's debts and building upkeep: a one-record family, so the value is part of the catalog fingerprint."""
    period_ticks: int = Field(..., ge=1, strict=True, description="Ticks of game time between two upkeep passes")


class BodyStateDefinition(CatalogBaseDefinition):
    """Schema for one body state: entered and left by a measure of the body, with its effect on the pace. The rows are part of the catalog fingerprint."""
    measure: Literal["health_share"] = Field(..., description="What is read on the body")
    worse_when: Literal["below", "above"] = Field(..., description="Which side of the thresholds is worse")
    enter: float = Field(..., ge=0.0, le=1.0, description="Held once the measure is strictly worse than this")
    leave: float = Field(..., ge=0.0, le=1.0, description="Left once the measure is this good or better")
    pace: float = Field(..., ge=1.0, description="A step takes this many times as long")

    @model_validator(mode="after")
    def validate_thresholds(self) -> "BodyStateDefinition":
        """Reject a leave threshold on the worse side of the enter threshold."""
        low, high = (self.enter, self.leave) if self.worse_when == "below" else (self.leave, self.enter)
        if low > high:
            raise ValueError("leave must not be worse than enter")
        return self


class AskSettingsDefinition(CatalogBaseDefinition):
    """Schema for the values of asking somebody for help: a one-record family like `blocker_settings`."""
    wait_days: int = Field(..., ge=1, strict=True, description="Days of game time before the same body is asked again")
    max_entries: int = Field(..., ge=1, strict=True, description="Safety cap on one asker's ask memory; a drop is counted")
    helpers_per_task: int = Field(..., ge=1, strict=True, description="Live agreements for one task at which the asker stops asking for it")
