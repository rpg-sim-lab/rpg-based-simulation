"""The perception gate's calibration (PERC 3a; TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT): the one-record catalog family
``data/content/perception/perception_settings.yaml`` (``PerceptionSettingsDefinition``).

It is a catalog family like ``navigation_experience_settings.yaml`` so its values are part of the catalog fingerprint, the run's identity. The values are read from the WARMED catalog (loaded once,
shape-validated by the schema), so there is no file read at tick time and no module-level state here. A catalog with no such record raises ``PerceptionSettingsError`` naming the file: there is no code
default (a value that moves a run belongs in data). The ladder-dependent checks are ``src.world.perception.gate.validate_perception_settings``.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Optional

from src.content.common_knowledge_seed import warmed_catalog

PERCEPTION_SETTINGS_FILE = "data/content/perception/perception_settings.yaml"
PERCEPTION_SETTINGS_ID = "perception_settings"


class PerceptionSettingsError(ValueError):
    """The catalog has no valid perception settings record, or a value fails a load check; the message names the file."""


@dataclass(frozen=True, slots=True)
class PerceptionSettings:
    """The gate's calibration (data/content/perception/perception_settings.yaml)."""
    perception_threshold: float
    distance_falloff_per_tile: float
    distance_factor_min: float
    night_vision_steps: int
    size_visibility: Mapping[str, str]
    settlement_region_types: Mapping[str, bool]  # region type (compiled kind, upper case) -> is a settlement
    place_perception_every_ticks: int
    known_places_per_kind: int
    place_signals: Mapping[str, Mapping[str, Any]]  # place kind -> {visibility, scent?, food_visible}
    home_food_radius_tiles: float  # starting knowledge only
    known_place_refresh_ticks: int  # a re-sight that changes only last_seen_tick refreshes it once the stored one is this old
    search_cell_tiles: int  # the SEARCH step: side of a world-anchored search cell
    search_mark_tiles: float  # a cell is swept when the body is this close to its centre
    search_cell_forget_ticks: int  # a swept mark expires after this many ticks
    search_cells_max: int  # bound on swept marks per body
    search_region_rings_max: int  # rings of regions the search widens by
    search_ring_gap_tiles: int  # a ring takes the regions within this gap (tiles, max(dx, dy) between bounds) of the previous ring
    search_stall_ticks: int  # SLOW_SEARCH (info): ticks without a new mark
    search_stuck_ticks: int  # STUCK (hard bar): ticks without a new mark while unswept cells remain
    search_look_wait_cells: int  # a look target in a farther tier opens after this many unexpired marks in the nearer tiers (or all their cells swept)
    place_recheck_ticks: int  # S2b-i: a place whose arrival refused the subject is not chosen again for this many ticks
    search_widen_hunger_onset: float  # hunger from which a search takes extra rings
    search_widen_hunger_step: float  # one more ring per this much hunger above the onset
    search_widen_rings_cap: int  # most extra rings
    search_night_hunger_line: float  # hunger from which a body may search in the dark at a reduced reach
    search_night_reach_tiles: float  # the reach its classes must still be perceived at
    search_night_utility_factor: float  # scales the escalation part of a night search's pull
    search_night_mark_forget_ticks: int  # life of a mark written under a night search
    lead_search_ticks: int  # S3: the counted ticks that mark a told region searched
    lead_search_recheck_ticks: int  # S3: how long the searched mark stands
    lead_search_give_up_ticks: int  # S3: how long a told region stays the destination before it is given up
    prey_sighting_ticks: int  # how long a body goes on remembering where it last saw game

    @property
    def undeclared_visibility(self) -> str:
        """A body with no declared size gives off the medium entry of the size map (one value, not a second one)."""
        return self.size_visibility["medium"]


def perception_settings(catalog: Optional[Any] = None) -> PerceptionSettings:
    """The gate's calibration from ``catalog`` (default: the warmed catalog)."""
    cat = warmed_catalog() if catalog is None else catalog
    record = getattr(cat, "perception_settings", {}).get(PERCEPTION_SETTINGS_ID)
    if record is None:
        raise PerceptionSettingsError(f"{PERCEPTION_SETTINGS_FILE}: no record with id {PERCEPTION_SETTINGS_ID!r}; the catalog did not load it or it failed its schema")
    return PerceptionSettings(
        float(record.perception_threshold), float(record.distance_falloff_per_tile), float(record.distance_factor_min), int(record.night_vision_steps),
        MappingProxyType(dict(record.size_visibility)),
        MappingProxyType(dict(record.settlement_region_types)),
        int(record.place_perception_every_ticks), int(record.known_places_per_kind),
        MappingProxyType({kind: MappingProxyType(dict(sig)) for kind, sig in record.place_signals.items()}),
        float(record.home_food_radius_tiles), int(record.known_place_refresh_ticks), int(record.search_cell_tiles), float(record.search_mark_tiles), int(record.search_cell_forget_ticks), int(record.search_cells_max),
        int(record.search_region_rings_max), int(record.search_ring_gap_tiles), int(record.search_stall_ticks), int(record.search_stuck_ticks), int(record.search_look_wait_cells), int(record.place_recheck_ticks),
        float(record.search_widen_hunger_onset), float(record.search_widen_hunger_step), int(record.search_widen_rings_cap), float(record.search_night_hunger_line),
        float(record.search_night_reach_tiles), float(record.search_night_utility_factor), int(record.search_night_mark_forget_ticks),
        int(record.lead_search_ticks), int(record.lead_search_recheck_ticks), int(record.lead_search_give_up_ticks),
        int(record.prey_sighting_ticks),
    )
