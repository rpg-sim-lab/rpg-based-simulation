"""Settings of the starvation watch (gate row V9): ``config/simulation_quality/starvation_watch.yaml``.

Read once at run start by the observability reset. A missing or invalid file returns ``None`` and logs: the run ledger then writes no watch section and V9 reads as
no-data, never as zero violations (a silent channel is not a pass). Nothing here touches simulation state.
"""
from __future__ import annotations

import logging
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

logger = logging.getLogger(__name__)

WATCH_SETTINGS_FILE = Path(__file__).resolve().parents[2] / "config" / "simulation_quality" / "starvation_watch.yaml"


@dataclass(frozen=True, slots=True)
class WatchSettings:
    """``stuck_ticks``: consecutive ticks at the starving line with no meal before a body is flagged. ``meal_min_drop``: the hunger drop that counts as a meal."""
    stuck_ticks: int
    meal_min_drop: float


def parse_watch_settings(raw: object, source: str) -> WatchSettings:
    """Validate a parsed file: stuck_ticks an int of at least 1 (no bool), meal_min_drop a positive number; the source is in every error."""
    if not isinstance(raw, dict):
        raise ValueError(f"{source}: expected a mapping with stuck_ticks and meal_min_drop")
    stuck, drop = raw.get("stuck_ticks"), raw.get("meal_min_drop")
    if isinstance(stuck, bool) or not isinstance(stuck, int) or stuck < 1:
        raise ValueError(f"{source}: stuck_ticks must be an integer of at least 1, got {stuck!r}")
    if isinstance(drop, bool) or not isinstance(drop, (int, float)) or not math.isfinite(drop) or drop <= 0:
        raise ValueError(f"{source}: meal_min_drop must be a finite number above 0, got {drop!r}")
    return WatchSettings(stuck_ticks=stuck, meal_min_drop=float(drop))


def load_watch_settings(path: Optional[os.PathLike] = None) -> Optional[WatchSettings]:
    """The watch settings, or None (logged) when the file is missing or invalid."""
    target = Path(path) if path is not None else WATCH_SETTINGS_FILE
    try:
        with open(target, "r", encoding="utf-8") as fh:
            return parse_watch_settings(yaml.safe_load(fh), str(target))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        logger.error("starvation watch settings unavailable (V9 reads no-data): %s", exc)
        return None
