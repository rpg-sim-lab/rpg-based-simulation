from __future__ import annotations
from collections.abc import Mapping
from collections.abc import Sequence
from enum import Enum
from pathlib import Path
from typing import Any, Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field, StrictFloat, StrictInt, ValidationError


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
    SURVIVAL = "SURVIVAL"


DEFAULT_MIN_EVENTS = 3  # the no-data floor when no pillar table is loaded (a legacy-format weights object)

# Below this many events a pillar reports no-data instead of a grade: a pillar scored from one or two events
# (for example the single PROGRESSION plateau penalty of a run with no XP) cannot tell "nothing happened" from "bad".
# The default floor for every pillar; the per-pillar value in use comes from ``ScoringWeights.min_events`` (pillars.yaml, read with the weights).
PILLAR_MIN_EVENTS: Mapping[PillarId, int] = {pillar: DEFAULT_MIN_EVENTS for pillar in PillarId}


class PillarEntry(BaseModel):
    """One entry of ``config/simulation_quality/pillars.yaml``; strictly typed, every field required except ``overall_weight``."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    phase_anchors: list[str]
    d01_tier: str = Field(min_length=1)
    min_events: StrictInt = Field(ge=1)
    scorer: Literal["hand", "table"]
    overall_weight: StrictFloat = Field(default=1.0, ge=0.0)  # 0: graded but outside the overall score and its data rule
    reference_volume: Optional[StrictFloat] = Field(default=None, gt=0.0)  # expected positive weight per tick of the baseline rows; None: never scaled


def validate_pillar_table(entries: Sequence[Any], source: str) -> tuple[PillarEntry, ...]:
    """Exactly one valid entry per ``PillarId`` member: each entry well-formed, no duplicate id, no id without a member, no member without an entry.

    ``source`` (the file path, or a name for a table passed in code) is in every error. Used for the file and for a table passed to ``build_all_scorers``."""
    parsed: list[PillarEntry] = []
    for index, entry in enumerate(entries):
        try:
            parsed.append(entry if isinstance(entry, PillarEntry) else PillarEntry.model_validate(entry))
        except ValidationError as exc:
            raise ValueError(f"{source}: pillar entry {index} is invalid: {exc}") from exc
    if not parsed:
        raise ValueError(f"{source}: no pillars listed")
    members = {p.value for p in PillarId}
    seen: set[str] = set()
    for entry in parsed:
        if entry.id in seen:
            raise ValueError(f"{source}: duplicate pillar '{entry.id}'")
        seen.add(entry.id)
        if entry.id not in members:
            raise ValueError(f"{source}: pillar '{entry.id}' has no PillarId member (add it to PillarId in pillars.py)")
    missing = sorted(members - seen)
    if missing:
        raise ValueError(f"{source}: PillarId members with no entry: {missing}")
    return tuple(parsed)


def load_pillar_table(path: Path) -> tuple[PillarEntry, ...]:
    """Read and validate a pillars file. Called with the weights file (``ScoringWeights.load`` reads ``pillars.yaml`` beside it), never at import."""
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    entries = (raw or {}).get("pillars") if isinstance(raw, dict) else None
    return validate_pillar_table(entries or [], str(path))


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
