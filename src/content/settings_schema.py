"""Schemas of one-record settings families, beside ``src.content.schema`` (which is at its module length limit)."""
from __future__ import annotations

from pydantic import Field

from src.content.schema import CatalogBaseDefinition


class UpkeepSettingsDefinition(CatalogBaseDefinition):
    """Schema for the period of a town's debts and building upkeep: a one-record family, so the value is part of the catalog fingerprint."""
    period_ticks: int = Field(..., ge=1, strict=True, description="Ticks of game time between two upkeep passes")
