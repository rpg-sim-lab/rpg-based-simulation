from __future__ import annotations
import logging
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Optional, Sequence, Union
import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.core.death_cause import DeathCause
from src.simulation_quality.pillars import DEFAULT_MIN_EVENTS, PillarEntry, PillarId, load_pillar_table


class DetectionParams(BaseModel):
    model_config = ConfigDict(frozen=True)

    loop_threshold: float
    window_size: int
    max_worst_events: int
    time_gates: dict[str, int]


ROW_FILE_KEYS = frozenset({"rows", "categories", "caps", "unscored_events", "context_events", "no_emitter_events"})
VIOLATION_CATEGORY = "violation"  # its events are bounded by ``caps.violation`` instead of ``caps.event``
VOLUME_LIMIT = 2.0  # a pillar whose added rows take its expected positive volume past this multiple of its reference needs a re-anchor

logger = logging.getLogger(__name__)


class ScoreCaps(BaseModel):
    """The largest contribution one event can make, as a magnitude."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event: float = Field(gt=0)
    violation: float = Field(gt=0)


# The payload fields a row may filter on, each with the values it may name. A new field is added here with its closed set of values.
CONDITION_VALUES: dict[str, frozenset[str]] = {"cause": frozenset(c.value for c in DeathCause)}


class RowCondition(BaseModel):
    """``when: {payload: <field>, in: [..]}``: the row scores only an event whose payload field holds one of the listed values."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    payload: str
    values: tuple[str, ...] = Field(alias="in", min_length=1)

    @model_validator(mode="after")
    def _known(self) -> "RowCondition":
        allowed = CONDITION_VALUES.get(self.payload)
        if allowed is None:
            raise ValueError(f"'when' names unknown payload field '{self.payload}' (known: {sorted(CONDITION_VALUES)})")
        unknown = sorted(set(self.values) - allowed)
        if unknown:
            raise ValueError(f"'when' lists unknown {self.payload} value(s) {unknown} (known: {sorted(allowed)})")
        return self

    def matches(self, payload: Mapping[str, Any]) -> bool:
        return payload.get(self.payload) in self.values


class WeightRow(BaseModel):
    """One data row: the weight of one scoring rule of one pillar, and the event types whose handling reads it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    pillar: str
    rule: str
    weight: float  # the row's own number, else its category's (filled at load)
    category: Optional[str] = None
    rate: Optional[float] = Field(default=None, ge=0.0)  # expected firings per 100 ticks; required on a positive row added after the reference volumes
    baseline: bool = False  # part of the row set the pillars' reference volumes were read from
    events: tuple[str, ...] = ()
    unread: bool = False
    when: Optional[RowCondition] = None  # read by the TableScorer only; refused on a hand-scored pillar at build

    @field_validator("when", mode="after")
    @classmethod
    def _needs_events(cls, value: Optional[RowCondition], info: Any) -> Optional[RowCondition]:
        if value is not None and not info.data.get("events"):
            raise ValueError("'when' needs a row that lists events")
        return value


class ScoringWeights(BaseModel):
    model_config = ConfigDict(frozen=True)

    pillar_rules: dict[str, dict[str, float]]
    rows: tuple[WeightRow, ...] = ()
    caps: Optional[ScoreCaps] = None  # None for a legacy-format weights object: no cap
    unscored_events: dict[str, str] = Field(default_factory=dict)
    context_events: dict[str, str] = Field(default_factory=dict)
    no_emitter_events: tuple[str, ...] = ()
    pillar_table: tuple[PillarEntry, ...] = ()  # pillars.yaml beside a rows-format weights file; empty for a legacy-format object
    grade_thresholds: dict[str, float]
    detection: DetectionParams
    _pillar_weights: dict[str, float] = {}
    _flat_rules: dict[str, float] = {}
    _ambiguous_keys: set[str] = set()
    _violation_rows: frozenset[tuple[str, Optional[str]]] = frozenset()  # (pillar, rule) of the violation category; built once, ``capped`` runs per scored event
    _positive_factors: dict[str, float] = {}  # V0 / V per pillar with a reference volume, built once

    @model_validator(mode="after")
    def _build_flat_index(self) -> "ScoringWeights":
        flat: dict[str, float] = {}
        seen_in: dict[str, set[str]] = {}
        for pillar_id, pillar_section in self.pillar_rules.items():
            for key, value in pillar_section.items():
                flat[key] = value
                seen_in.setdefault(key, set()).add(pillar_id)
        ambiguous = {key for key, pillars in seen_in.items() if len(pillars) > 1}
        object.__setattr__(self, "_flat_rules", flat)
        object.__setattr__(self, "_ambiguous_keys", ambiguous)
        object.__setattr__(self, "_violation_rows", frozenset((r.pillar, r.rule) for r in self.rows if r.category == VIOLATION_CATEGORY))
        volumes = {entry.id: self._reference_and_current_volume(entry.id) for entry in self.pillar_table}
        object.__setattr__(self, "_positive_factors", {pillar: v[0] / v[1] for pillar, v in volumes.items() if v is not None})
        return self

    def for_pillar(self, pillar_id: Union[str, PillarId]) -> "PillarWeightsView":
        # `PillarId` mixes in `str`, but its `Enum.__str__` override means bare
        # `str(pillar_id)` renders as "PillarId.WORLD", not "WORLD" — `.value` is
        # required to normalize an enum member to its plain pillar-name string.
        key = pillar_id.value if isinstance(pillar_id, PillarId) else str(pillar_id)
        rules = self.pillar_rules.get(key)
        if rules is None:
            raise KeyError(
                f"ScoringWeights.for_pillar: unknown pillar '{key}'. "
                f"Available pillars: {sorted(self.pillar_rules.keys())}"
            )
        return PillarWeightsView(key, rules, self)

    @classmethod
    def load(
        cls,
        weights_path: str,
        grade_path: str,
        detection_path: str,
        profile: str = "default",
    ) -> "ScoringWeights":
        with open(weights_path, "r", encoding="utf-8") as fh:
            raw_weights: dict[str, Any] = yaml.safe_load(fh)

        with open(grade_path, "r", encoding="utf-8") as fh:
            raw_grades: dict[str, Any] = yaml.safe_load(fh)

        with open(detection_path, "r", encoding="utf-8") as fh:
            raw_detection: dict[str, Any] = yaml.safe_load(fh)

        rows: tuple[WeightRow, ...] = ()
        if "rows" in raw_weights:
            rows = _read_rows(raw_weights)
            pillar_rules = _rules_from_rows(rows)
        else:
            pillar_rules = _legacy_rules(raw_weights)

        grade_thresholds: dict[str, float] = {str(k): float(v) for k, v in raw_grades.items()}

        detection = DetectionParams(
            loop_threshold=float(raw_detection["loop_threshold"]),
            window_size=int(raw_detection["window_size"]),
            max_worst_events=int(raw_detection["max_worst_events"]),
            time_gates={str(k): int(v) for k, v in raw_detection.get("time_gates", {}).items()},
        )

        extras = _read_row_lists(weights_path)
        if rows:  # a rows-format file has its pillars file beside it, read in the same load (the same file the scorers and the min-events floor come from)
            extras["pillar_table"] = load_pillar_table(Path(os.path.dirname(weights_path)) / "pillars.yaml")
        instance = cls(
            pillar_rules=pillar_rules,
            rows=rows,
            **extras,
            grade_thresholds=grade_thresholds,
            detection=detection,
        )

        profile_weights = cls._load_profile_weights(weights_path, profile)
        object.__setattr__(instance, "_pillar_weights", profile_weights)

        for pillar in instance.pillars_over_volume_limit():
            logger.warning("SimQ pillar %s: rows added since its reference volume take it past %sx; that change needs its own re-anchor", pillar, VOLUME_LIMIT)
        return instance

    def capped(self, pillar_id: str, rules: Sequence[str], delta: float) -> float:
        """``delta`` bounded to the cap of the event that fired ``rules`` in ``pillar_id``: the violation cap if any of them is a violation row, else the event cap."""
        if self.caps is None:
            return delta
        limit = self.caps.violation if any((pillar_id, rule) in self._violation_rows for rule in rules) else self.caps.event
        return max(-limit, min(limit, delta))

    def _reference_and_current_volume(self, pillar_id: str) -> Optional[tuple[float, float]]:
        """``(V0, V)``: the pillar's reference volume (expected positive weight per tick) and that volume with the rows added since; None without a reference."""
        entry = next((e for e in self.pillar_table if e.id == pillar_id), None)
        if entry is None or entry.reference_volume is None:
            return None
        added = sum(
            (row.rate or 0.0) / 100.0 * self.capped(pillar_id, (row.rule,), row.weight)
            for row in self.rows
            if row.pillar == pillar_id and not row.baseline and not row.unread and row.weight > 0
        )
        return entry.reference_volume, entry.reference_volume + added

    def positive_factor(self, pillar_id: str) -> float:
        """``V0 / V``: what a pillar's positive contributions are multiplied by, so a new row does not inflate the pillar. 1.0 while no row was added."""
        return self._positive_factors.get(pillar_id, 1.0)

    def pillars_over_volume_limit(self) -> list[str]:
        """Pillars whose added rows take ``V`` above ``VOLUME_LIMIT`` times ``V0``."""
        found = []
        for entry in self.pillar_table:
            volumes = self._reference_and_current_volume(entry.id)
            if volumes is not None and volumes[1] > VOLUME_LIMIT * volumes[0]:
                found.append(entry.id)
        return found

    @staticmethod
    def _load_profile_weights(weights_path: str, profile: str) -> dict[str, float]:
        profiles_dir = os.path.join(os.path.dirname(weights_path), "profiles")
        profile_path = os.path.join(profiles_dir, f"{profile}.yaml")
        if not os.path.exists(profile_path):
            return {}
        with open(profile_path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        overrides = data.get("pillar_weights", {}) if data else {}
        return {str(k): float(v) for k, v in overrides.items()}

    def __getitem__(self, key: str) -> float:
        if key in self._ambiguous_keys:
            owning_pillars = sorted(
                pillar_id
                for pillar_id, rules in self.pillar_rules.items()
                if key in rules
            )
            raise KeyError(
                f"ScoringWeights: rule key '{key}' is declared in multiple pillars "
                f"({owning_pillars}) — use ScoringWeights.for_pillar(pillar_id)['{key}'] "
                f"instead of a bare top-level lookup for this key."
            )
        value = self._flat_rules.get(key)
        if value is None:
            raise KeyError(
                f"ScoringWeights: rule key '{key}' not found in any pillar section. "
                f"Available keys: {sorted(self._flat_rules.keys())}"
            )
        return value

    def int_param(self, key: str) -> int:
        try:
            return self.detection.time_gates[key]
        except KeyError:
            raise KeyError(
                f"ScoringWeights.int_param: time gate '{key}' not found in detection_params. "
                f"Available keys: {sorted(self.detection.time_gates.keys())}"
            )

    def pillar_weight(self, pillar_id: str) -> float:
        """The pillar's weight in the overall score: the profile's, else the pillar table's ``overall_weight``, else 1.0."""
        key = str(pillar_id)
        if key in self._pillar_weights:
            return self._pillar_weights[key]
        return next((entry.overall_weight for entry in self.pillar_table if entry.id == key), 1.0)

    def min_events(self, pillar_id: Union[str, PillarId]) -> int:
        """The no-data floor of a pillar: its pillars.yaml entry, or the default when no table was loaded."""
        key = pillar_id.value if isinstance(pillar_id, PillarId) else str(pillar_id)
        for entry in self.pillar_table:
            if entry.id == key:
                return entry.min_events
        return DEFAULT_MIN_EVENTS


def _read_rows(raw: dict[str, Any]) -> tuple[WeightRow, ...]:
    """The rows of a rows-format file; refuses a mixed or unknown-key file and an empty or null ``rows``."""
    extra = sorted(set(raw) - ROW_FILE_KEYS)
    if extra:
        raise ValueError(
            f"scoring_weights.yaml: a rows-format file may hold only {sorted(ROW_FILE_KEYS)}; found {extra} "
            "(legacy pillar sections and unknown keys are refused)"
        )
    if not raw["rows"]:
        raise ValueError("scoring_weights.yaml: 'rows' is empty or null; a rows-format file needs at least one row")
    categories = {str(k): float(v) for k, v in (raw.get("categories") or {}).items()}
    rows = []
    for row in raw["rows"]:
        rows.append(WeightRow(**_with_category_weight(row, categories)))
    return tuple(rows)


def _with_category_weight(row: dict[str, Any], categories: Mapping[str, float]) -> dict[str, Any]:
    """The row with its weight filled from its category; refuses an unknown category, a weight that only repeats the default, and an added positive row without a rate."""
    where = f"scoring_weights.yaml: row pillar '{row.get('pillar')}' rule '{row.get('rule')}'"
    category = row.get("category")
    if category is not None and category not in categories:
        raise ValueError(f"{where}: unknown category '{category}' (known: {sorted(categories)})")
    if "weight" in row:
        if category is not None and float(row["weight"]) == categories[category]:
            raise ValueError(f"{where}: weight {row['weight']} repeats its category's default; drop it")
        filled = dict(row)
    elif category is None:
        raise ValueError(f"{where}: needs a weight or a category")
    else:
        filled = {**row, "weight": categories[category]}
    if categories and float(filled["weight"]) > 0 and not filled.get("baseline") and not float(filled.get("rate") or 0.0) > 0:
        raise ValueError(f"{where}: a positive row added to the file needs 'rate' above 0 (expected firings per 100 ticks)")
    return filled


def _rules_from_rows(rows: tuple[WeightRow, ...]) -> dict[str, dict[str, float]]:
    """pillar -> rule -> weight; refuses a pillar that is not a PillarId and a duplicate (pillar, rule)."""
    known_pillars = {p.value for p in PillarId}
    pillar_rules: dict[str, dict[str, float]] = {}
    for row in rows:
        if row.pillar not in known_pillars:
            raise ValueError(f"scoring_weights.yaml: row pillar '{row.pillar}' is not a PillarId (rule '{row.rule}')")
        section = pillar_rules.setdefault(row.pillar, {})
        if row.rule in section:
            raise ValueError(f"scoring_weights.yaml: duplicate row for pillar '{row.pillar}' rule '{row.rule}'")
        section[row.rule] = row.weight
    return pillar_rules


def _legacy_rules(raw: dict[str, Any]) -> dict[str, dict[str, float]]:
    """The legacy format: one mapping of rule -> number per pillar section."""
    pillar_rules: dict[str, dict[str, float]] = {}
    for pillar_key, rules in raw.items():
        if not isinstance(rules, dict):
            raise ValueError(f"scoring_weights.yaml: pillar '{pillar_key}' must be a mapping of rule_key -> float")
        pillar_rules[str(pillar_key)] = {str(k): float(v) for k, v in rules.items()}
    return pillar_rules


def _read_row_lists(weights_path: str) -> dict[str, Any]:
    """The three event lists of a rows-format weights file (empty for a legacy file)."""
    with open(weights_path, "r", encoding="utf-8") as fh:
        raw: dict[str, Any] = yaml.safe_load(fh)
    if "rows" not in raw:
        return {}
    return {
        "caps": ScoreCaps(**raw["caps"]) if raw.get("caps") else None,
        "unscored_events": {str(k): str(v) for k, v in (raw.get("unscored_events") or {}).items()},
        "context_events": {str(k): str(v) for k, v in (raw.get("context_events") or {}).items()},
        "no_emitter_events": tuple(str(e) for e in (raw.get("no_emitter_events") or ())),
    }


class PillarWeightsView:
    """A pillar-scoped read window onto a `ScoringWeights` instance.

    Returned by `ScoringWeights.for_pillar(pillar_id)`. Reads only from that pillar's own
    `pillar_rules` section, so a rule key declared in more than one pillar section resolves
    to the calling pillar's own declared value rather than colliding with another pillar's.
    """

    def __init__(self, pillar_id: str, rules: dict[str, float], parent: "ScoringWeights") -> None:
        self._pillar_id = pillar_id
        self._rules = rules
        self._parent = parent

    def __getitem__(self, key: str) -> float:
        try:
            return self._rules[key]
        except KeyError:
            raise KeyError(
                f"ScoringWeights: rule key '{key}' not found in pillar '{self._pillar_id}'. "
                f"Available keys for this pillar: {sorted(self._rules.keys())}"
            )

    def int_param(self, key: str) -> int:
        return self._parent.int_param(key)

    def pillar_weight(self, pillar_id: str) -> float:
        return self._parent.pillar_weight(pillar_id)
