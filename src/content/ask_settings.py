"""The values of asking somebody for help (data/content/strategy/ask_settings.yaml)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from src.content.common_knowledge_seed import warmed_catalog

ASK_SETTINGS_FILE = "data/content/strategy/ask_settings.yaml"


@dataclass(frozen=True)
class AskSettings:
    """``wait_days`` before the same body is asked again; ``max_entries`` of one asker's ask memory; ``helpers_per_task`` live agreements per task;
    ``help_bid_base`` and ``help_bid_per_trust`` of a helper's score for the walk to the told place."""
    wait_days: int
    max_entries: int
    helpers_per_task: int
    help_bid_base: float
    help_bid_per_trust: float


def ask_settings(catalog: Optional[Any] = None) -> AskSettings:
    """The ask settings from ``catalog`` (default: the warmed catalog). There is no code default."""
    record = getattr(warmed_catalog() if catalog is None else catalog, "ask_settings", {}).get("ask_settings")
    if record is None:
        raise ValueError(f"{ASK_SETTINGS_FILE}: no record with id 'ask_settings'; the catalog did not load it or it failed its schema")
    return AskSettings(int(record.wait_days), int(record.max_entries), int(record.helpers_per_task),
                       float(record.help_bid_base), float(record.help_bid_per_trust))
