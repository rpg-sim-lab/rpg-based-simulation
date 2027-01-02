"""
PerceptionGate — data-driven entity perception gating via sense profiles.

Design constraints:
- Read-only: never mutates entity state or catalog state
- Deterministic: same inputs → same result
- Data-driven: all sense strengths come from catalog sense profiles, no species scripts
- Upstream of relation projection: gates raw detection capability only
- Senses come from the body's SPECIES only (PERC-02, derived at read: catalog.species[species_of(entity)].sense_profile); nothing is stored on the body
- A body's own attributes lengthen every scored sense (the ``sense_reach`` rows of the attribute uses table); touch is not lengthened
- A species in content always has a profile (a missing one is a typed error); a body whose species is not in content at all (test fixtures only) is
  `unprofiled`: it perceives with the baseline senses, is counted per species (`unprofiled_counts`, observability, not durable state) and logged at DEBUG
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from src.content.attribute_uses import attribute_uses
from src.content.perception_settings import (
    PerceptionSettings,
    PerceptionSettingsError,
    perception_settings,
)
from src.content.repository import CatalogRepository
from src.content.species_senses import species_sense_profile
from src.core.derived_stats import attribute_amount
from src.core.species import SenseProfileError, species_of  # noqa: F401  (SenseProfileError is re-exported for callers of the gate)
from src.core.state import AttributeComponent
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.perception_signals import LIVING_SCENT_LEVEL, STILL_ACTIVITY_LEVEL

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Level → float mapping
# ---------------------------------------------------------------------------

_LEVEL_TO_FLOAT: Dict[str, float] = {
    "very_high": 1.0,
    "high": 0.9,
    "medium_high": 0.75,
    "medium": 0.6,
    "low_medium": 0.45,
    "low": 0.3,
    "very_low": 0.1,
    "none": 0.0,
}

DEFAULT_ALERTNESS = 0.5  # the alertness a caller that passes none gets (no src caller passes one: tests/unit/world/test_perception_calibration.py guards that; the threshold margin below holds only at this value)

# PERC-02 touch (rpg-designer ruling 2026-11-18): every bodily kind feels a body that is next to it. It is a channel, not a score term: it needs no light, no movement and
# no profile entry, and it changes no other channel's score. `reach` (context) is the Chebyshev tile distance the caller measured; a context without `reach` gets no touch (a forgotten key never means "always perceived").
CHANNEL_TOUCH = "touch"
TOUCH_REACH = 1

# PERC-02 (owner Q2a, #715 6937049127): at night vision counts `night_vision_steps` (data/content/perception/perception_settings.yaml) levels lower on this ladder unless the profile declares night_vision.
_LEVEL_LADDER = ("very_high", "high", "medium_high", "medium", "low_medium", "low", "very_low", "none")


def _lower_level(val: Optional[str], steps: int) -> Optional[str]:
    """The level `steps` rungs down the ladder (floor `none`); an unknown level is returned unchanged."""
    if val is None:
        return None
    key = val.lower().replace("-", "_")
    if key not in _LEVEL_LADDER:
        return val
    return _LEVEL_LADDER[min(len(_LEVEL_LADDER) - 1, _LEVEL_LADDER.index(key) + steps)]


def _level(val: Optional[str]) -> float:
    if val is None:
        return 0.0
    return _LEVEL_TO_FLOAT.get(val.lower().replace("-", "_"), 0.0)


def _add_touch(signals_used: List[str], max_score: float, reach: Optional[float]) -> float:
    """Touch (PERC-02): a body within TOUCH_REACH tiles is felt. Appends the channel and returns the confidence score: contact alone is certain (1.0),
    while a pair already perceived by a scored channel keeps that channel's score. No `reach` (the caller measured none) means no touch."""
    if reach is None or reach > TOUCH_REACH:
        return max_score
    certain = not signals_used
    signals_used.append(CHANNEL_TOUCH)
    return 1.0 if certain else max_score


# ---------------------------------------------------------------------------
# Channel mapping: sense field → target signal key
# ---------------------------------------------------------------------------

_SENSE_TO_SIGNAL: Dict[str, str] = {
    "vision": "visibility",
    "hearing": "noise",
    "smell": "scent",
    "magic_sense": "magic_signal",
    "life_sense": "life_signal",
    "vibration": "vibration",
    "social_reading": "social_signal",
}

_BASELINE_SENSE: Dict[str, str] = {
    "vision": "medium",
    "hearing": "medium",
    "smell": "low",
    "magic_sense": "none",
    "social_reading": "medium",
}


# ---------------------------------------------------------------------------
# Output model
# ---------------------------------------------------------------------------

class PerceptionResult(BaseModel):
    """Result of a single perception check."""

    model_config = ConfigDict(frozen=True)

    perceived: bool
    confidence: float = Field(ge=0.0, le=1.0)
    signals_used: List[str]
    profile_source: str  # sense profile id used, or "baseline_humanoid"


# ---------------------------------------------------------------------------
# Gate
# ---------------------------------------------------------------------------

def still_body_ceiling() -> float:
    """The best score a STILL living body can get on any channel but vision, from a baseline observer at distance 0 and the default alertness: the larger of hearing x a still body's noise and smell x a living
    body's scent (and the other baseline senses against the other still signals, which are none). A threshold at or below it would let a still body be heard or smelled, so vision (by size) would stop being the only way
    to see one. 0.135 with today's ladder (0.6 x 0.3 x 0.75)."""
    still = {"noise": STILL_ACTIVITY_LEVEL, "vibration": STILL_ACTIVITY_LEVEL, "scent": LIVING_SCENT_LEVEL, "life_signal": LIVING_SCENT_LEVEL}
    alert = 0.5 + 0.5 * DEFAULT_ALERTNESS
    best = 0.0
    for sense_field, signal_key in _SENSE_TO_SIGNAL.items():
        if sense_field == "vision":
            continue
        best = max(best, _level(_BASELINE_SENSE.get(sense_field)) * _level(still.get(signal_key)) * alert)
    return best


def validate_perception_settings(settings: PerceptionSettings) -> None:
    """The load checks that need the ladder (the schema checks the shapes): the threshold must be STRICTLY above the still-body ceiling, and the distance-factor floor must not admit by itself
    (floor x the maximum sense, signal, terrain and alertness factors, all 1.0, below the threshold). Raises ``PerceptionSettingsError`` naming the values."""
    if settings.search_cell_tiles + settings.search_mark_tiles > DEFAULT_RADIUS:
        raise PerceptionSettingsError(
            f"search_cell_tiles {settings.search_cell_tiles} + search_mark_tiles {settings.search_mark_tiles} must not exceed the place-perception bound {DEFAULT_RADIUS}: "
            "a body marked within search_mark_tiles of a cell's centre could not perceive its far corner, so the mark would claim a cell it did not see")
    if settings.place_recheck_ticks < 2 * settings.known_place_refresh_ticks:
        raise PerceptionSettingsError(
            f"place_recheck_ticks {settings.place_recheck_ticks} must be at least twice known_place_refresh_ticks {settings.known_place_refresh_ticks}: a re-sight refresh must not outlast half of the window a refusal is held for")
    if settings.search_night_reach_tiles > settings.search_cell_tiles + settings.search_mark_tiles:
        raise PerceptionSettingsError(
            f"search_night_reach_tiles {settings.search_night_reach_tiles} must not exceed search_cell_tiles + search_mark_tiles: a night search is a reduced one")
    if settings.search_cell_forget_ticks - settings.search_night_mark_forget_ticks <= 2 * settings.place_perception_every_ticks:
        raise PerceptionSettingsError(
            f"search_night_mark_forget_ticks {settings.search_night_mark_forget_ticks} must be shorter than search_cell_forget_ticks {settings.search_cell_forget_ticks} by more than two perception cadences: a night mark is told apart by its backdated age")
    ceiling = still_body_ceiling()
    if settings.perception_threshold <= ceiling:
        raise PerceptionSettingsError(
            f"perception_threshold {settings.perception_threshold} must be strictly above the still-body ceiling {ceiling:.4f} (baseline hearing x a still body's noise, smell x scent, at alertness {DEFAULT_ALERTNESS}): "
            "a lower value lets a still body be heard or smelled, not only seen")
    if settings.distance_factor_min >= settings.perception_threshold:
        raise PerceptionSettingsError(
            f"distance_factor_min {settings.distance_factor_min} x the maximum sense, signal, terrain and alertness factors (1.0) must stay below perception_threshold {settings.perception_threshold}: the floor alone would admit a channel")


class PerceptionGate:
    """
    Checks whether a source entity can perceive a target/event given its sense
    profile, distance, terrain context, and the target's emitted signals.

    Usage::

        gate = PerceptionGate(catalog)
        result = gate.can_perceive(source_entity, target_signals, context)
    """

    def __init__(self, catalog: CatalogRepository) -> None:
        self._catalog = catalog
        self.settings: PerceptionSettings = perception_settings(catalog)  # read once: the catalog is loaded before the gate is built
        validate_perception_settings(self.settings)
        self.unprofiled_counts: Dict[str, int] = {}  # species id (or kind) -> reads by a body whose species is not in content; observability, not durable state

    def can_perceive(
        self,
        source_entity: Any,
        target_signals: Any,
        context: Optional[Dict[str, Any]] = None,
    ) -> PerceptionResult:
        """
        Determine whether source_entity detects the target.

        Args:
            source_entity: The perceiving body; its senses come from its species (``species_of``, the catalog's ``sense_profile``), nothing is stored on the body.
            target_signals: Dict or object with signal fields (visibility, noise, scent,
                            magic_signal, life_signal, vibration, social_signal).
                            All fields are optional; absent signals default to "none".
            context: Optional dict with:
                - distance (float, default 1.0): the Manhattan tile distance, the scored channels' distance term
                - terrain_modifier (float 0–1, default 1.0): environmental penalty
                - alertness (float 0–1, default 0.5): source's current alertness
                - reach (float, optional): the Chebyshev tile distance between the two bodies; a body at reach <= TOUCH_REACH is felt by touch; absent = no touch
                - night (bool, default False): it is the night half of the day; vision counts two levels lower unless the profile declares night_vision

        Returns:
            PerceptionResult with perceived, confidence, signals_used, profile_source.
        """
        ctx = context or {}
        distance: float = float(ctx.get("distance", 1.0))
        terrain_mod: float = float(ctx.get("terrain_modifier", 1.0))
        alertness: float = float(ctx.get("alertness", DEFAULT_ALERTNESS))

        # Clamp modifiers
        distance = max(0.0, distance)
        terrain_mod = max(0.0, min(1.0, terrain_mod))
        alertness = max(0.0, min(1.0, alertness))

        # Distance factor: linear falloff with a floor (both data: perception_settings), over the distance as this body's senses have it
        settings = self.settings
        distance_factor = max(settings.distance_factor_min, 1.0 - distance / self._reach_factor(source_entity) * settings.distance_falloff_per_tile)

        # Load sense profile
        sense_strengths, profile_source, night_vision = self._load_sense_strengths(source_entity)
        if bool(ctx.get("night", False)) and not night_vision:
            sense_strengths = dict(sense_strengths)
            sense_strengths["vision"] = _lower_level(sense_strengths.get("vision"), settings.night_vision_steps) or "none"

        # Extract target signals
        signals = _extract_signals(target_signals)

        # Evaluate each channel
        signals_used: List[str] = []
        max_score = 0.0

        for sense_field, signal_key in _SENSE_TO_SIGNAL.items():
            sense_val = sense_strengths.get(sense_field, "none")
            signal_val = signals.get(signal_key, "none")

            sense_strength = _level(sense_val)
            signal_strength = _level(signal_val)

            if sense_strength == 0.0 or signal_strength == 0.0:
                continue

            score = sense_strength * signal_strength * distance_factor * terrain_mod * (0.5 + alertness * 0.5)
            if score >= settings.perception_threshold:
                signals_used.append(signal_key)
                if score > max_score:
                    max_score = score

        reach = ctx.get("reach")
        max_score = _add_touch(signals_used, max_score, None if reach is None else float(reach))
        perceived = len(signals_used) > 0
        confidence = min(1.0, max_score)

        return PerceptionResult(
            perceived=perceived,
            confidence=confidence,
            signals_used=signals_used,
            profile_source=profile_source,
        )

    def sight_bound(self, entity: Any) -> float:
        """The distance past which no scored channel of this body can reach the threshold: the best sense, signal and terrain at the default alertness,
        solved for the distance. A bound for a wide query only; the gate still decides each pair."""
        settings = self.settings
        needed = settings.perception_threshold / (0.5 + DEFAULT_ALERTNESS * 0.5)
        return (1.0 - needed) / settings.distance_falloff_per_tile * self._reach_factor(entity)

    def _reach_factor(self, entity: Any) -> float:
        """How many times as far this body's senses reach: 1 and what the ``sense_reach`` rows add. A source without attributes (a test stand-in) has 1."""
        attributes = getattr(entity, "attributes", None)
        if not isinstance(attributes, AttributeComponent):
            return 1.0
        return 1.0 + attribute_amount(attribute_uses(self._catalog), "sense_reach", attributes)

    def _load_sense_strengths(
        self,
        entity: Any,
    ) -> tuple[Dict[str, str], str, bool]:
        """The sense field values, the profile id used and whether it declares night vision, derived from the body's species (the one read site)."""
        species_id = species_of(entity)
        defn = species_sense_profile(self._catalog, species_id)
        if defn is None:
            self.unprofiled_counts[species_id] = self.unprofiled_counts.get(species_id, 0) + 1
            logger.debug("unprofiled body: species %r is not in content; baseline senses", species_id)
            return dict(_BASELINE_SENSE), "baseline_humanoid", False
        strengths = {
            field: getattr(defn, field)
            for field in _SENSE_TO_SIGNAL
            if getattr(defn, field, None) is not None
        }
        return strengths, defn.id, bool(defn.night_vision)


# ---------------------------------------------------------------------------
# Signal extraction helper
# ---------------------------------------------------------------------------

def _extract_signals(target: Any) -> Dict[str, str]:
    """Extract signal fields from a dict or attribute-bearing object."""
    signal_keys = set(_SENSE_TO_SIGNAL.values())
    if isinstance(target, dict):
        return {k: v for k, v in target.items() if k in signal_keys}
    result: Dict[str, str] = {}
    for key in signal_keys:
        val = getattr(target, key, None)
        if val is not None:
            result[key] = val
    return result
