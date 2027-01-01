"""Schema of ``data/content/strategy/interruption_settings.yaml``: when a held action is interrupted, and what wakes a body with a running action."""
from __future__ import annotations

from typing import Dict, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.content.schema import CatalogBaseDefinition

#: The events that can wake a body with a running action; the code knows what each means, the data says whether it counts.
BUSY_WAKE_WORDS = ("hit", "threat", "cry", "need", "target_gone", "action_ended", "swing_seen")


class InterruptionSettingsError(ValueError):
    """The catalog has no valid interruption settings record; the message names the file."""


class StimulusSpec(BaseModel):
    """One stimulus of the interruption rule."""
    model_config = ConfigDict(extra="forbid")
    check_every_ticks: int = Field(..., ge=1, strict=True, description="ticks between checks, staggered by entity id")
    strength: Optional[float] = Field(None, ge=0.0, description="the stimulus's strength, for one that is not read as a value off the body")


class InterruptionSettingsDefinition(CatalogBaseDefinition):
    """Schema for the interruption rule's numbers: a one-record family, so they are part of the catalog fingerprint."""
    holds: Dict[str, float] = Field(..., description="held action -> the strength a stimulus needs to interrupt it")
    stimuli: Dict[str, StimulusSpec] = Field(..., description="stimulus name -> how it is checked")
    busy_wakes: Dict[str, bool] = Field(..., strict=True, description="event -> whether it wakes a body with a running action")

    @model_validator(mode="after")
    def every_busy_wake_is_named(self) -> "InterruptionSettingsDefinition":
        """Each known event has its line, and there is no other."""
        if set(self.busy_wakes) != set(BUSY_WAKE_WORDS):
            raise ValueError(f"busy_wakes needs exactly {', '.join(BUSY_WAKE_WORDS)}; got {sorted(self.busy_wakes)}")
        return self

    @model_validator(mode="after")
    def a_hit_has_a_strength(self) -> "InterruptionSettingsDefinition":
        """A hit stimulus must carry its own strength."""
        if "hit" in self.stimuli and self.stimuli["hit"].strength is None:
            raise ValueError("the hit stimulus needs a strength: it is not a value read off the body")
        return self
