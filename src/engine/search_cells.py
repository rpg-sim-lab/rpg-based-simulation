"""The SEARCH cell rule (M1 item 4, slice S2a; TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES; owner #1045 7509610684 and 7510347234; plan v12).

A subject that knows no way to meet its need searches the world in WORLD-ANCHORED CELLS of ``search_cell_tiles`` tiles a side. It walks to the nearest cell it has not swept, and a cell is swept when the
known-places phase marks it (``SpatialMemory.swept_cells``: cell -> tick). Every function here is PURE: it reads the state and the body, draws no random number, and writes nothing (the marks are written
by ``KnownPlacesPhase`` only). Kind-neutral: no kind, role or name is read.

* A cell's target is its centre snapped to the nearest standable tile INSIDE the search area (``static_obstruction`` is None); a cell with no such tile counts as swept at read time, with no mark written.
* The area: a homed body (a leash and a home) searches the cells whose target is inside its range; with the range searched out and pressing hunger (``entity_hunger_is_pressing``, the escalation onset; owner Q-S1) it widens by
  ``search_region_rings_max`` rings of adjacent regions. An unhomed body searches the region that holds it, then widens the same way. Rings are searched in order: ring N+1 only once ring N is swept.
* Two regions are ADJACENT when their inclusive bounds touch (a gap of at most one tile) along a shared edge of at least one tile (an overlap also counts); a corner contact does not. Candidates sort by region id.
* A mark older than ``search_cell_forget_ticks`` counts as unswept again.
"""
from __future__ import annotations

import math
from dataclasses import replace
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from src.content.perception_settings import PerceptionSettings
from src.core.cognition import SpatialMemory
from src.core.navigation_experience import NavCause, NavigationExperience, RingEvidence
from src.core.standable_tile import static_obstruction
from src.engine.need_pull import entity_hunger_is_pressing
from src.engine.spatial_query import SpatialQueryService

Cell = Tuple[int, int]
NEED_PROJECT_KINDS = frozenset({"hunger", "fatigue"})  # the need kinds a give-up record's purpose may carry (navigation_purpose: "hunger" / "fatigue" are the need-project kinds)
GIVE_UP_CAUSES = frozenset({NavCause.OSCILLATION, NavCause.RING_BLOCKED})  # OCCUPIED is waiting, never failure


def cell_of(pos: Tuple[float, float], side: int) -> Cell:
    """The world-anchored cell holding ``pos``."""
    return (int(math.floor(float(pos[0]) / side)), int(math.floor(float(pos[1]) / side)))


def cell_centre(cell: Cell, side: int) -> Tuple[float, float]:
    """The geometric centre of ``cell``."""
    return (cell[0] * side + side / 2.0, cell[1] * side + side / 2.0)


def is_swept(spatial: SpatialMemory, cell: Cell, now: int, forget: int) -> bool:
    """True when ``cell`` holds a mark younger than the forget window."""
    tick = spatial.swept_cells.get(cell)
    return tick is not None and int(now) - int(tick) < int(forget)


def _bounds(region: Any) -> Tuple[int, int, int, int]:
    x0, y0, x1, y1 = region.bounds
    return (int(math.floor(x0)), int(math.floor(y0)), int(math.ceil(x1)), int(math.ceil(y1)))


def adjacent(a: Any, b: Any) -> bool:
    """Two distinct regions are adjacent when their inclusive bounds touch (gap of at most one tile) along an edge of at least one tile (a one-tile shared edge counts), or overlap; a corner contact is not adjacency."""
    ax0, ay0, ax1, ay1 = _bounds(a)
    bx0, by0, bx1, by1 = _bounds(b)
    ox, oy = min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0)
    return (ox >= 0 and oy >= -1) or (oy >= 0 and ox >= -1)


def _ring_regions(state: Any, start: Iterable[Any], rings: int) -> List[Any]:
    """``start`` widened by ``rings`` rings of adjacent regions, sorted by id."""
    found: Dict[str, Any] = {r.id: r for r in start}
    frontier = list(found.values())
    for _ in range(rings):
        nxt: Dict[str, Any] = {}
        for region in sorted(state.regions.values(), key=lambda r: r.id):
            if region.id in found or region.id in nxt:
                continue
            if any(adjacent(region, f) for f in frontier):
                nxt[region.id] = region
        found.update(nxt)
        frontier = list(nxt.values())
    return [found[k] for k in sorted(found)]


def _in_regions(regions: List[Any], tile: Cell) -> bool:
    return any(x0 <= tile[0] <= x1 and y0 <= tile[1] <= y1 for x0, y0, x1, y1 in (_bounds(r) for r in regions))


def snapped_target(state: Any, cell: Cell, side: int, allowed: Any = None) -> Optional[Cell]:
    """The standable tile of ``cell`` nearest its centre (Manhattan, ties by smaller (y, x)), restricted to ``allowed(tile)`` when given; None when the cell has no such tile."""
    cx, cy = cell_centre(cell, side)
    best, best_key = None, None
    for y in range(cell[1] * side, cell[1] * side + side):
        for x in range(cell[0] * side, cell[0] * side + side):
            key = (abs(x - cx) + abs(y - cy), y, x)
            if best_key is not None and key >= best_key:
                continue
            if static_obstruction((x, y), state) is not None or (allowed is not None and not allowed((x, y))):
                continue
            best, best_key = (x, y), key
    return best


def _cells_over(bounds: Iterable[Tuple[int, int, int, int]], side: int) -> Set[Cell]:
    out: Set[Cell] = set()
    for x0, y0, x1, y1 in bounds:
        for cy in range(y0 // side, y1 // side + 1):
            for cx in range(x0 // side, x1 // side + 1):
                out.add((cx, cy))
    return out


def _homed(entity: Any) -> bool:
    nav = entity.navigation
    return nav.home_position is not None and float(nav.leash_radius or 0.0) > 0


def _area_tiers(state: Any, entity: Any, settings: PerceptionSettings) -> List[Tuple[Set[Cell], Any]]:
    """The search tiers, nearest first: each is (candidate cells, allowed(tile) predicate). Empty when the body has no region to search in."""
    side, rings = settings.search_cell_tiles, settings.search_region_rings_max
    nav = entity.navigation
    pos = (float(nav.position[0]), float(nav.position[1]))
    tiers: List[Tuple[Set[Cell], Any]] = []
    if _homed(entity):
        hx, hy, leash = float(nav.home_position[0]), float(nav.home_position[1]), float(nav.leash_radius)

        def in_range(tile: Cell) -> bool:
            return abs(tile[0] - hx) + abs(tile[1] - hy) <= leash

        box = (int(math.floor(hx - leash)), int(math.floor(hy - leash)), int(math.ceil(hx + leash)), int(math.ceil(hy + leash)))
        tiers.append((_cells_over([box], side), in_range))
        if entity_hunger_is_pressing(entity) and rings > 0:   # owner Q-S1 (designer: pressing hunger, the escalation onset, not the starving line): a homed body widens once its range is searched out
            home_region = SpatialQueryService.get_region_at(state, (hx, hy)) or SpatialQueryService.get_region_at(state, pos)
            if home_region is not None:
                wide = _ring_regions(state, [home_region], rings)
                tiers.append((_cells_over([_bounds(r) for r in wide], side), lambda t, w=wide: _in_regions(w, t)))
        return tiers
    region = SpatialQueryService.get_region_at(state, pos)
    if region is None:
        return []
    for ring in range(rings + 1):
        wide = _ring_regions(state, [region], ring)
        tiers.append((_cells_over([_bounds(r) for r in wide], side), lambda t, w=wide: _in_regions(w, t)))
    return tiers


def next_search_target(state: Any, entity: Any, settings: PerceptionSettings) -> Optional[Tuple[Optional[Tuple[float, float]], bool]]:
    """The nearest unswept cell's target. Returns (target, False) when one is found, (None, True) when every cell of every tier is swept (SEARCHED_OUT), None when the body has no region to search in.
    Nearest = Manhattan from the body to the cell's centre, ties by (cy, cx); a cell with no standable tile in the area counts as swept."""
    tiers = _area_tiers(state, entity, settings)
    if not tiers:
        return None
    side, now, forget = settings.search_cell_tiles, int(state.tick), settings.search_cell_forget_ticks
    spatial = entity.cognition.memory.spatial
    px, py = float(entity.navigation.position[0]), float(entity.navigation.position[1])
    for cells, allowed in tiers:
        for cell in sorted(cells, key=lambda c: (abs(cell_centre(c, side)[0] - px) + abs(cell_centre(c, side)[1] - py), c[1], c[0])):
            if is_swept(spatial, cell, now, forget):
                continue
            target = snapped_target(state, cell, side, allowed)
            if target is not None:
                return ((float(target[0]), float(target[1])), False)
    return (None, True)


def cell_target(state: Any, entity: Any, settings: PerceptionSettings, cell: Cell) -> Optional[Cell]:
    """The tile the body would walk to for ``cell`` (the snap inside the first tier that holds the cell), or None when no tier has a standable tile there. The mark pass measures arrival against THIS tile."""
    for cells, allowed in _area_tiers(state, entity, settings):
        if cell in cells:
            target = snapped_target(state, cell, settings.search_cell_tiles, allowed)
            if target is not None:
                return target
    return None


def cell_is_swept_at_read(spatial: SpatialMemory, pos: Tuple[float, float], now: int, settings: PerceptionSettings) -> bool:
    """True when the cell holding ``pos`` is swept and unexpired (a look step stays closed while its cell is)."""
    return is_swept(spatial, cell_of(pos, settings.search_cell_tiles), now, settings.search_cell_forget_ticks)


def hunger_project_active(entity: Any) -> bool:
    strat = entity.strategic
    current = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    return (current is not None and str(getattr(current.kind, "value", current.kind)) == "hunger"
            and str(getattr(current.status, "value", current.status)).lower() == "active")


def _giveup_marks(records: Iterable[NavigationExperience], spatial: SpatialMemory, now: int, settings: PerceptionSettings) -> Dict[Cell, int]:
    """Cells to mark from the navigation experiences (plan v12 A8, V12-1): the record's NEED purpose, whatever its status, a give-up cause (never OCCUPIED), not BODIES-only evidence; applied when its
    ``observed_tick`` is newer than the cell's mark and inside the forget window. Idempotent: a record already applied writes nothing."""
    out: Dict[Cell, int] = {}
    for r in records:
        if r.cause not in GIVE_UP_CAUSES or r.purpose.project_kind not in NEED_PROJECT_KINDS:
            continue
        if r.ring_evidence and all(e is RingEvidence.BODIES for e in r.ring_evidence):
            continue
        if now - int(r.observed_tick) >= settings.search_cell_forget_ticks:
            continue
        cell = cell_of(r.target_tile, settings.search_cell_tiles)
        have = spatial.swept_cells.get(cell)
        if (have is None or int(r.observed_tick) > int(have)) and int(r.observed_tick) > int(out.get(cell, -1)):
            out[cell] = int(r.observed_tick)
    return out


def marks_for(state: Any, entity: Any, spatial: SpatialMemory, records: Iterable[NavigationExperience], settings: PerceptionSettings, settlement_positions: Iterable[Tuple[float, float]]) -> Dict[Cell, int]:
    """The cells this body marks swept this tick: give-up marks (gated on the RECORD's need purpose), and, for a body on an active hunger project only, the proximity mark (within ``search_mark_tiles`` of
    the cell centre or of its snapped target) and the arrival marks (the town centre within RETREAT_ARRIVAL_RADIUS, a known settlement place within one tile). A wanderer with no need project marks
    nothing but give-ups."""
    now, side = int(state.tick), settings.search_cell_tiles
    marks = _giveup_marks(records, spatial, now, settings)
    if not hunger_project_active(entity):
        return marks
    from src.core.combat_constants import RETREAT_ARRIVAL_RADIUS
    px, py = float(entity.navigation.position[0]), float(entity.navigation.position[1])
    forget = settings.search_cell_forget_ticks
    here = cell_of((px, py), side)
    if not is_swept(spatial, here, now, forget):
        cx, cy = cell_centre(here, side)
        close = abs(px - cx) + abs(py - cy) <= settings.search_mark_tiles
        if not close:
            snap = cell_target(state, entity, settings, here)
            close = snap is not None and abs(px - snap[0]) + abs(py - snap[1]) <= settings.search_mark_tiles
        if close:
            marks[here] = now
    tc = (float(state.town_center[0]), float(state.town_center[1]))
    if abs(px - tc[0]) + abs(py - tc[1]) <= RETREAT_ARRIVAL_RADIUS:
        cell = cell_of(tc, side)
        if not is_swept(spatial, cell, now, forget):
            marks[cell] = now
    for pos in settlement_positions:
        if abs(px - pos[0]) + abs(py - pos[1]) <= 1.0:
            cell = cell_of(pos, side)
            if not is_swept(spatial, cell, now, forget):
                marks[cell] = now
    return marks


def with_marks(spatial: SpatialMemory, marks: Dict[Cell, int], now: int, settings: PerceptionSettings) -> SpatialMemory:
    """``spatial`` with ``marks`` written, expired marks pruned and the bound ``search_cells_max`` kept (the oldest tick goes first, ties by the smaller cell). Returns ``spatial`` itself when nothing changes."""
    if not marks:
        return spatial
    merged: Dict[Cell, int] = dict(spatial.swept_cells)
    changed = False
    for cell, tick in marks.items():
        if merged.get(cell) != tick:
            merged[cell] = tick
            changed = True
    if not changed:
        return spatial
    forget = settings.search_cell_forget_ticks
    merged = {c: t for c, t in merged.items() if int(now) - int(t) < forget}
    if len(merged) > settings.search_cells_max:
        keep = sorted(merged, key=lambda c: (merged[c], c))[len(merged) - settings.search_cells_max:]   # ascending (tick, cell): the front is evicted
        merged = {c: merged[c] for c in keep}
    return replace(spatial, swept_cells=merged)
