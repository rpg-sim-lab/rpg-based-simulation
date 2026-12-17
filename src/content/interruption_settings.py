"""What it takes to interrupt a held action (owner #1093 7652092887): the one-record catalog family ``data/content/strategy/interruption_settings.yaml``
(``InterruptionSettingsDefinition``), read from the WARMED catalog. There is no code default (a value that moves a run belongs in data).
"""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog
from src.content.schema import InterruptionSettingsDefinition

INTERRUPTION_SETTINGS_FILE = "data/content/strategy/interruption_settings.yaml"
INTERRUPTION_SETTINGS_ID = "interruption_settings"


class InterruptionSettingsError(ValueError):
    """The catalog has no valid interruption settings record; the message names the file."""


def interruption_settings(catalog: Optional[Any] = None) -> InterruptionSettingsDefinition:
    """The record from ``catalog`` (default: the warmed catalog). Returned as it is: this is read once per sleeper per tick."""
    cat = warmed_catalog() if catalog is None else catalog
    record: Optional[InterruptionSettingsDefinition] = getattr(cat, "interruption_settings", {}).get(INTERRUPTION_SETTINGS_ID)
    if record is None:
        raise InterruptionSettingsError(f"{INTERRUPTION_SETTINGS_FILE}: no record with id {INTERRUPTION_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return record
