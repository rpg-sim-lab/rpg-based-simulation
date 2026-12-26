"""Schemas of data files that hold rule settings; new ones go here."""
from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from src.content.schema import CatalogBaseDefinition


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
