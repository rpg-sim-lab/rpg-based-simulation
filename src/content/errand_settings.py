"""The errands' numbers and option rows: the one-record catalog family ``data/content/strategy/errand_settings.yaml`` (``ErrandSettingsDefinition``).

Read from the warmed catalog; a catalog with no such record raises ``ErrandSettingsError``: there is no silent default."""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import ErrandSettingsDefinition

ERRAND_SETTINGS_FILE = "data/content/strategy/errand_settings.yaml"
ERRAND_SETTINGS_ID = "errand_settings"


class ErrandSettingsError(ValueError):
    """The catalog has no valid errand settings record; the message names the file."""


def errand_settings(catalog: Optional[Any] = None) -> ErrandSettingsDefinition:
    """The errand settings from ``catalog`` (default: the warmed catalog). The record is returned as it is held: this is read for every body every goal pass."""
    cat = warmed_catalog() if catalog is None else catalog
    record: Optional[ErrandSettingsDefinition] = getattr(cat, "errand_settings", {}).get(ERRAND_SETTINGS_ID)
    if record is None:
        raise ErrandSettingsError(f"{ERRAND_SETTINGS_FILE}: no record with id {ERRAND_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record
