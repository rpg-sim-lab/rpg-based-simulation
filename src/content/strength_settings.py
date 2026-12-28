"""The strength goal's ways, their bid numbers and what a lesson costs and gives: the one-record catalog family ``data/content/strategy/strength_settings.yaml``
(``StrengthSettingsDefinition``).

Read from the warmed catalog; a catalog with no such record raises ``StrengthSettingsError``: there is no silent default."""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import StrengthSettingsDefinition

STRENGTH_SETTINGS_FILE = "data/content/strategy/strength_settings.yaml"
STRENGTH_SETTINGS_ID = "strength_settings"


class StrengthSettingsError(ValueError):
    """The catalog has no valid strength settings record; the message names the file."""


def strength_settings(catalog: Optional[Any] = None) -> StrengthSettingsDefinition:
    """The strength settings from ``catalog`` (default: the warmed catalog). The record is returned as it is held: this is read for every body every goal pass."""
    cat = warmed_catalog() if catalog is None else catalog
    record: Optional[StrengthSettingsDefinition] = getattr(cat, "strength_settings", {}).get(STRENGTH_SETTINGS_ID)
    if record is None:
        raise StrengthSettingsError(f"{STRENGTH_SETTINGS_FILE}: no record with id {STRENGTH_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record
