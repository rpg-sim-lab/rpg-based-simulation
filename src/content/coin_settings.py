"""The coin numbers: the one-record catalog family ``data/content/strategy/coin_settings.yaml`` (``CoinSettingsDefinition``).

Read from the warmed catalog; a catalog with no such record raises ``CoinSettingsError``: there is no silent default."""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.settings_schema import CoinSettingsDefinition

COIN_SETTINGS_FILE = "data/content/strategy/coin_settings.yaml"
COIN_SETTINGS_ID = "coin_settings"


class CoinSettingsError(ValueError):
    """The catalog has no valid coin settings record; the message names the file."""


def coin_settings(catalog: Optional[Any] = None) -> CoinSettingsDefinition:
    """The coin settings from ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    record: Optional[CoinSettingsDefinition] = getattr(cat, "coin_settings", {}).get(COIN_SETTINGS_ID)
    if record is None:
        raise CoinSettingsError(f"{COIN_SETTINGS_FILE}: no record with id {COIN_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record
