"""The numbers of a blow: the reader of the one-record catalog family ``data/content/combat/blow_settings.yaml`` (``BlowSettingsDefinition``).

Read from the WARMED catalog, so there is no file read at tick time; the values are part of the catalog fingerprint. A catalog with no valid record raises ``BlowSettingsError``
naming the file: there is no number in code."""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import (
    BLOW_SETTINGS_FILE,
    BlowSettingsDefinition,
    BlowSettingsError,
)

BLOW_SETTINGS_ID = "blow_settings"


def blow_settings(catalog: Optional[Any] = None) -> BlowSettingsDefinition:
    """The record of ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    index = getattr(cat, "blow_settings", None)
    record = index.get(BLOW_SETTINGS_ID) if isinstance(index, dict) else None
    if not isinstance(record, BlowSettingsDefinition):
        raise BlowSettingsError(f"{BLOW_SETTINGS_FILE}: no record with id {BLOW_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record
