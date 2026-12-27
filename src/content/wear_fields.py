"""What a body model says about putting on carried gear."""
from __future__ import annotations

from pydantic import BaseModel, Field


class WearFields(BaseModel):
    """Mixed into ``BodyModelDefinition``."""
    wear_min_gain: float = Field(0.0, ge=0.0, description="Gear score a carried item must gain over the worn one before this body spends a turn putting it on")
    wear_reach_loss: float = Field(0.0, ge=0.0, description="Gear score a weapon loses, carried or worn, per tile its reach is short of the body's own reach")
