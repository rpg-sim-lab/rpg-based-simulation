"""What the land and the towns have left at the end of a run (the nightly batch's ``land_towns`` block).

Three numbers from 0 to 100 against the start of the run, never over 100: ``resources`` (how full the places are over the last stretch, food and
material places apart, the lower one), ``livable_land`` (the share of land, by region area, whose danger has not grown by more than the smallest
change) and ``working_buildings`` (of those that worked at the start, the ones not closed at every reading of the last stretch and not wrecked).
A number that nothing in the world can carry is left out and ``counts`` says why; a run that cannot be read is ``{"not_read": reason}``.

The replay holds changes only, so this starts from a recompile of the world and carries values forward. The carried values must equal the run's
final state. That catches a stream that is missing or wrong at the end, not every missed change.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional

import yaml

from src.core.items import food_class
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tools.rpg_measure.replay_reader import ReplayError, iter_updates
from tools.test_architecture.nightly_batch_repeat import check_manifest

CONFIG = Path("tools/test_architecture/nightly_batch/config.yaml")
SORTS = ("food", "material")


@dataclass
class Place:
    charges: float
    most: int
    yields: str


@dataclass
class Region:
    area: float
    danger: float


@dataclass
class Building:
    hp: int
    max_hp: int
    functional: bool

    @property
    def works(self) -> bool:
        return self.functional and self.hp > 0


@dataclass
class Land:
    places: Dict[int, Place]
    regions: Dict[str, Region]
    buildings: Dict[int, Building]


def settings(path: Path = CONFIG) -> Dict[str, Any]:
    return dict(yaml.safe_load(Path(path).read_text(encoding="utf-8"))["land_towns"])


def land_of(state: Any) -> Land:
    """The values this block reads, taken from a world state."""
    return Land(
        {i: Place(n.remaining_charges, n.max_charges, n.yields_item) for i, n in state.resource_nodes.items()},
        {i: Region(float((r.bounds[2] - r.bounds[0]) * (r.bounds[3] - r.bounds[1])), r.hazard_level) for i, r in state.regions.items()},
        {i: Building(b.hp, b.max_hp, b.functional) for i, b in state.buildings.items()},
    )


def initial_land(world: str, seed: int) -> Land:
    spec, context = WorldRepository(os.path.join("data", "worlds")).load_world_with_context(world)
    state, _report = WorldCompiler.compile(spec, seed, context=context)
    return land_of(state)


def _apply_places(land: Land, update: Mapping[str, Any]) -> None:
    for key, change in (update.get("node_updates") or {}).items():
        place = land.places.get(int(key))
        if place is not None:
            place.charges += change.get("charges_delta") or 0
    for record in update.get("nodes_add") or []:
        land.places[record["id"]] = Place(record["remaining_charges"], record["max_charges"], record["yields_item"])


def apply_tick(land: Land, update: Mapping[str, Any]) -> None:
    """One replay record, by the apply path's rules (``ApplyPlanBuilder``): health stays in [0, max_hp] and a building at 0 HP does not work."""
    _apply_places(land, update)
    for key, change in (update.get("world_updates") or {}).items():
        region = land.regions.get(key)
        if region is not None and change.get("hazard_level_set") is not None:
            region.danger = change["hazard_level_set"]
    for key, change in (update.get("building_updates") or {}).items():
        building = land.buildings.get(int(key))
        if building is None:
            continue
        building.hp = max(0, min(building.max_hp, building.hp + (change.get("hp_delta") or 0)))
        if change.get("functional_set") is not None:
            building.functional = change["functional_set"]
        if building.hp == 0:
            building.functional = False


def differences(carried: Land, final: Land) -> List[str]:
    """The sorts in which the values carried forward are not the run's final ones."""
    return [name for name, a, b in (("places", carried.places, final.places), ("regions", carried.regions, final.regions),
                                    ("buildings", carried.buildings, final.buildings)) if a != b]


def reading_ticks(ticks: int, every: int, last: int) -> List[int]:
    """The run's end and every ``every`` ticks before it, inside the last ``last`` ticks."""
    return sorted(range(ticks, max(ticks - last, 0), -every))


def _fullness(land: Land, sort: str, is_food: Callable[[str], bool]) -> Optional[float]:
    shares = [p.charges / p.most for p in land.places.values() if p.most > 0 and is_food(p.yields) == (sort == "food")]
    return sum(shares) / len(shares) if shares else None


def is_food_item(item_id: str) -> bool:
    return food_class(item_id) is not None


@dataclass
class Readings:
    """What the last stretch showed: each sort's fullness at every reading, and the buildings that worked at one of them at least."""

    fullness: Dict[str, List[float]]
    worked: set
    count: int = 0

    def take(self, land: Land, is_food: Callable[[str], bool]) -> None:
        self.count += 1
        for sort in SORTS:
            value = _fullness(land, sort, is_food)
            if value is not None:
                self.fullness[sort].append(value)
        self.worked.update(i for i, b in land.buildings.items() if b.works)


def _resources(start: Land, read: Readings, is_food: Callable[[str], bool], counts: Dict[str, Any]) -> Optional[float]:
    shares = []
    for sort in SORTS:
        places = sum(1 for p in start.places.values() if is_food(p.yields) == (sort == "food"))
        base = _fullness(start, sort, is_food)
        left = sum(read.fullness[sort]) / len(read.fullness[sort]) if read.fullness[sort] else None
        counts[f"{sort}_places"] = places
        if base is None or left is None:
            counts[f"{sort}_not_counted"] = f"no {sort} place at the start"
        elif base == 0:
            counts[f"{sort}_not_counted"] = f"every {sort} place was empty at the start"
        else:
            shares.append(min(100.0, 100.0 * left / base))
            counts[f"{sort}_share"] = round(shares[-1], 1)
    return min(shares) if shares else None


def _livable(start: Land, end: Land, smallest: float, counts: Dict[str, Any]) -> Optional[float]:
    total = sum(r.area for r in start.regions.values())
    grown = [i for i, r in start.regions.items() if end.regions[i].danger - r.danger > smallest + 1e-9]
    counts["regions"], counts["regions_more_dangerous"] = len(start.regions), len(grown)
    counts["largest_danger_growth"] = round(max((end.regions[i].danger - r.danger for i, r in start.regions.items()), default=0.0), 4)
    if total <= 0:
        counts["livable_land_not_counted"] = "no region with an area"
        return None
    return 100.0 * (total - sum(start.regions[i].area for i in grown)) / total


def _buildings(start: Land, end: Land, worked: set, counts: Dict[str, Any]) -> Optional[float]:
    working = [i for i, b in start.buildings.items() if b.works]
    left = [i for i in working if i in worked and end.buildings[i].hp > 0]
    counts["buildings"], counts["working_at_start"], counts["working_left"] = len(start.buildings), len(working), len(left)
    if not working:
        counts["working_buildings_not_counted"] = "no working building at the start"
        return None
    return 100.0 * len(left) / len(working)


def measure(start: Land, updates: Any, final: Land, ticks: int, options: Mapping[str, Any],
            is_food: Callable[[str], bool] = is_food_item) -> Dict[str, Any]:
    """The block of one run from its start, its replay records ``(tick, update)`` and its final values. Raises ``ReplayError`` when they do not fit."""
    land = Land({i: Place(**vars(p)) for i, p in start.places.items()}, {i: Region(**vars(r)) for i, r in start.regions.items()},
                {i: Building(**vars(b)) for i, b in start.buildings.items()})
    at = set(reading_ticks(ticks, options["read_every_ticks"], options["last_stretch_ticks"]))
    read = Readings({sort: [] for sort in SORTS}, set())
    seen = 0
    for tick, update in updates:
        seen += 1
        apply_tick(land, update)
        if tick + 1 in at:  # record ``t`` is the change that leads from tick ``t`` to ``t + 1``
            read.take(land, is_food)
    if seen != ticks:
        raise ReplayError(f"the replay holds {seen} tick(s) of {ticks}")
    wrong = differences(land, final)
    if wrong:
        raise ReplayError(f"the values carried forward are not the final state's: {', '.join(wrong)}")
    counts: Dict[str, Any] = {"readings": read.count}
    values = {
        "resources": _resources(start, read, is_food, counts),
        "livable_land": _livable(start, land, options["danger_smallest_change"], counts),
        "working_buildings": _buildings(start, land, read.worked, counts),
    }
    block: Dict[str, Any] = {key: round(value, 1) for key, value in values.items() if value is not None}
    block["counts"] = counts
    return block


def land_towns(run_artifacts: Any) -> Dict[str, Any]:
    """The block, or ``{not_read}``: a run that cannot be read is never 0 or 100."""
    try:
        run_dir = Path(run_artifacts.run_dir)
        start = initial_land(run_artifacts.world, run_artifacts.seed)
        check_manifest(run_dir)
        return measure(start, iter_updates(run_dir), land_of(run_artifacts.state), run_artifacts.ticks, settings())
    except (ReplayError, OSError, KeyError, TypeError, ValueError, AttributeError, IndexError, RuntimeError, yaml.YAMLError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}
