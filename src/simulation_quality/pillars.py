from __future__ import annotations
from collections.abc import Mapping
from enum import Enum
from pathlib import Path
from typing import Any

import yaml


class PillarId(str, Enum):
    COGNITION = "COGNITION"
    AGENCY = "AGENCY"
    COMBAT = "COMBAT"
    FACTION = "FACTION"
    ECONOMY = "ECONOMY"
    PROGRESSION = "PROGRESSION"
    SOCIAL = "SOCIAL"
    INFORMATION = "INFORMATION"
    WORLD = "WORLD"
    NARRATIVE = "NARRATIVE"


DEFAULT_MIN_EVENTS = 3  # used when a pillar entry names no min_events

_PILLARS_FILE = Path(__file__).resolve().parents[2] / "config" / "simulation_quality" / "pillars.yaml"


def load_pillar_table(path: Path = _PILLARS_FILE) -> list[dict[str, Any]]:
    """The pillar entries of ``config/simulation_quality/pillars.yaml``, validated: unique ids, each id a ``PillarId`` member, a known ``scorer`` kind."""
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    entries: list[dict[str, Any]] = list((raw or {}).get("pillars") or [])
    if not entries:
        raise ValueError(f"{path}: no pillars listed")
    seen: set[str] = set()
    members = {p.value for p in PillarId}
    for entry in entries:
        pid = str(entry.get("id"))
        if pid in seen:
            raise ValueError(f"{path}: duplicate pillar '{pid}'")
        seen.add(pid)
        if pid not in members:
            raise ValueError(f"{path}: pillar '{pid}' has no PillarId member (add it to PillarId in pillars.py)")
        if entry.get("scorer") not in ("hand", "table"):
            raise ValueError(f"{path}: pillar '{pid}' scorer must be 'hand' or 'table'")
    missing = sorted(members - seen)
    if missing:
        raise ValueError(f"{path}: PillarId members with no entry: {missing}")
    return entries


_TABLE = load_pillar_table()

# Below this many events a pillar reports no-data instead of a grade: a pillar scored from one or two events
# (for example the single PROGRESSION plateau penalty of a run with no XP) cannot tell "nothing happened" from "bad".
PILLAR_MIN_EVENTS: Mapping[PillarId, int] = {PillarId(e["id"]): int(e.get("min_events", DEFAULT_MIN_EVENTS)) for e in _TABLE}

PILLAR_METADATA: dict[str, dict[str, Any]] = {
    PillarId(e["id"]): {
        "name": e["name"],
        "description": e["description"],
        "phase_anchors": list(e["phase_anchors"]),
        "d01_tier": e["d01_tier"],
    }
    for e in _TABLE
}

# Pre-calibration grade threshold estimates.
# These constants are the single source of truth — never hardcode in scorers or report builders.
# Calibrated values will be set in TCK-20260628-SIMQ-E7-CALIBRATE.
GRADE_THRESHOLDS: dict[str, float] = {
    "S": 2.0,
    "A": 0.5,
    "B": 0.0,
    "C": -0.5,
    "D": -1.0,
}
