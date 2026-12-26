"""The one upkeep period of the world (data/content/world/upkeep_settings.yaml)."""
from __future__ import annotations

from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog

UPKEEP_SETTINGS_FILE = "data/content/world/upkeep_settings.yaml"


def upkeep_period_ticks(catalog: Optional[Any] = None) -> int:
    """Ticks of game time between two upkeep passes, from ``catalog`` (default: the warmed catalog). There is no code default."""
    record = getattr(warmed_catalog() if catalog is None else catalog, "upkeep_settings", {}).get("upkeep_settings")
    if record is None:
        raise ValueError(f"{UPKEEP_SETTINGS_FILE}: no record with id 'upkeep_settings'; the catalog did not load it or it failed its schema")
    return int(record.period_ticks)
