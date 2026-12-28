"""The gear goal's ways and their bid numbers: the one-record catalog family ``data/content/strategy/gear_settings.yaml`` (``GearSettingsDefinition``).

Read from the warmed catalog; a catalog with no such record raises ``GearSettingsError``: there is no silent default."""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import GearSettingsDefinition

GEAR_SETTINGS_FILE = "data/content/strategy/gear_settings.yaml"
GEAR_SETTINGS_ID = "gear_settings"


class GearSettingsError(ValueError):
    """The catalog has no valid gear settings record; the message names the file."""


def gear_settings(catalog: Optional[Any] = None) -> GearSettingsDefinition:
    """The gear settings from ``catalog`` (default: the warmed catalog). The record is returned as it is held: this is read for every body every goal pass."""
    cat = warmed_catalog() if catalog is None else catalog
    record: Optional[GearSettingsDefinition] = getattr(cat, "gear_settings", {}).get(GEAR_SETTINGS_ID)
    if record is None:
        raise GearSettingsError(f"{GEAR_SETTINGS_FILE}: no record with id {GEAR_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record
