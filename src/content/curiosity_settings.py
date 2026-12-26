"""The curiosity goal's bid numbers and option rows: the one-record catalog family ``data/content/strategy/curiosity_settings.yaml`` (``CuriositySettingsDefinition``).

Read from the warmed catalog; a catalog with no such record raises ``CuriositySettingsError``: there is no silent default."""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import CuriositySettingsDefinition

CURIOSITY_SETTINGS_FILE = "data/content/strategy/curiosity_settings.yaml"
CURIOSITY_SETTINGS_ID = "curiosity_settings"


class CuriositySettingsError(ValueError):
    """The catalog has no valid curiosity settings record; the message names the file."""


def curiosity_settings(catalog: Optional[Any] = None) -> CuriositySettingsDefinition:
    """The curiosity settings from ``catalog`` (default: the warmed catalog). The record is returned as it is held: this is read for every body every goal pass."""
    cat = warmed_catalog() if catalog is None else catalog
    record: Optional[CuriositySettingsDefinition] = getattr(cat, "curiosity_settings", {}).get(CURIOSITY_SETTINGS_ID)
    if record is None:
        raise CuriositySettingsError(f"{CURIOSITY_SETTINGS_FILE}: no record with id {CURIOSITY_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record
