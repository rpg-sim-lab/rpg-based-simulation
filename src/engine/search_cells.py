"""The SEARCH cell rule (M1 item 4, slice S2a; TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES; owner #1045 7509610684 and 7510347234; plan v12).

A subject that knows no way to meet its need searches the world in WORLD-ANCHORED CELLS of ``search_cell_tiles`` tiles a side. It walks to the nearest cell it has not swept, and a cell is swept when the
known-places phase marks it (``SpatialMemory.swept_cells``: cell -> tick). Every function here is PURE: it reads the state and the body, draws no random number, and writes nothing (the marks are written
by ``KnownPlacesPhase`` only). Kind-neutral: no kind, role or name is read.

* A cell's target is its centre snapped to the nearest standable tile INSIDE the search area (``static_obstruction`` is None); a cell with no such tile counts as swept at read time, with no mark written.
* The area: a homed body (a leash and a home) searches the cells whose target is inside its range; with the range searched out and pressing hunger (``entity_hunger_is_pressing``, the escalation onset; owner Q-S1) it widens by
  ``search_region_rings_max`` rings of regions, plus ``extra_rings(hunger)`` for a starving body (not one with a leash). An unhomed body searches the region that holds it (a body in no region starts from the nearest region by the same gap), then widens the same way. Rings are searched in order: ring N+1 only once ring N is swept.
* A ring is GAP-BASED (owner #1045 7518315598 / 7521688023; designer ruling a47ed5b3): the next ring is every region not yet in the area whose GAP to a region of the current ring is at most ``search_ring_gap_tiles``. The gap between two rectangles
  is ``max(dx, dy)`` of the distances between their inclusive bounds, 0 when they touch or overlap. Candidates sort by region id. (``adjacent`` is kept as a pure helper; the ring no longer reads it.)
* A mark older than ``search_cell_forget_ticks`` counts as unswept again.
* A place counts only for what it can give this body (rpg-designer, 2027-01-01). No town can feed a body that keeps no coin: its rings start from every wild region that holds its tile (a homed body: its home's), and inside a ring it
  takes the cells a settlement region holds last. Nothing changes for a body that keeps coin.
"""
from __future__ import annotations

import math
from dataclasses import replace
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

from src.content.perception_settings import PerceptionSettings
from src.core.cognition import SpatialMemory
from src.core.combat_constants import RETREAT_ARRIVAL_RADIUS
from src.core.navigation_experience import NavCause, NavigationExperience, RingEvidence
from src.core.standable_tile import static_obstruction
from src.engine.need_pull import entity_hunger_is_pressing
from src.engine.perceived_neighbours import DEFAULT_RADIUS
from src.engine.serves import keeps_coin
from src.engine.spatial_query import SpatialQueryService
from src.strategy.errand import walking_errand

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


def region_gap(a: Any, b: Any) -> int:
    """The gap between two regions' inclusive bounds: ``max(dx, dy)`` of the empty distance on each axis, 0 when they touch or overlap."""
    ax0, ay0, ax1, ay1 = _bounds(a)
    bx0, by0, bx1, by1 = _bounds(b)
    return max(0, bx0 - ax1, ax0 - bx1, by0 - ay1, ay0 - by1)


def _point_gap(pos: Tuple[float, float], region: Any) -> float:
    """The gap from a point to a region's bounds (0 inside)."""
    x0, y0, x1, y1 = _bounds(region)
    return max(0.0, x0 - pos[0], pos[0] - x1, y0 - pos[1], pos[1] - y1)


def _start_region(state: Any, *points: Tuple[float, float]) -> Optional[Any]:
    """The region holding the first point that lies in one; else the region nearest the last point by the same gap (ties by id); None when the world has no region."""
    for point in points:
        region = SpatialQueryService.get_region_at(state, point)
        if region is not None:
            return region
    if not state.regions:
        return None
    return min(state.regions.values(), key=lambda r: (_point_gap(points[-1], r), r.id))


def _town_regions(state: Any, settings: PerceptionSettings) -> List[Any]:
    """The regions whose type ``settlement_region_types`` declares a settlement."""
    return [r for r in state.regions.values() if settings.settlement_region_types.get(str(r.kind).upper(), False)]


def _search_start(state: Any, entity: Any, settings: PerceptionSettings, *points: Tuple[float, float]) -> List[Any]:
    """The regions the rings of this body start from, sorted by id. A body no town can feed (it keeps no coin): every wild region that holds the first point. For a body that keeps coin, and where no wild region holds that point, the one
    ``_start_region`` gives; empty when the world has no region."""
    if not keeps_coin(entity):
        towns = {r.id for r in _town_regions(state, settings)}
        wild = [r for _, r in sorted(state.regions.items()) if r.id not in towns and _in_regions([r], points[0])]
        if wild:
            return wild
    region = _start_region(state, *points)
    return [] if region is None else [region]


def _town_cells_last(state: Any, entity: Any, settings: PerceptionSettings, order: Callable[[Cell], Any]) -> Callable[[Cell], Any]:
    """``order`` with the town cells after the others, for a body no town can feed (it keeps no coin): it still takes them, last. A town cell: a settlement region holds its centre, also where wild land lies over it.
    ``order`` itself for a body that keeps coin."""
    if keeps_coin(entity):
        return order
    towns, side = _town_regions(state, settings), settings.search_cell_tiles
    return lambda cell: (_in_regions(towns, cell_centre(cell, side)), order(cell))


def _within_gap(state: Any, found: Dict[str, Any], frontier: List[Any], gap: int) -> Dict[str, Any]:
    """The regions not yet found that lie within ``gap`` tiles of the frontier."""
    return {r.id: r for r in sorted(state.regions.values(), key=lambda r: r.id) if r.id not in found and any(region_gap(r, f) <= gap for f in frontier)}


def _nearest_remaining(state: Any, found: Dict[str, Any], edge: List[Any]) -> Dict[str, Any]:
    """The not-yet-found region(s) at the smallest gap from ``edge``, or none when every region is found."""
    rest = [(min(region_gap(r, f) for f in edge), r) for r in state.regions.values() if r.id not in found]
    if not rest:
        return {}
    nearest = min(g for g, _ in rest)
    return {r.id: r for g, r in rest if g == nearest}


def _ring_regions(state: Any, start: Iterable[Any], rings: int, gap: int, reach_from: Optional[int] = None) -> List[Any]:
    """``start`` widened by ``rings`` rings: each ring adds the regions within ``gap`` tiles of the previous ring. From ring index ``reach_from`` on (the hunger rings), a ring that would add none takes the
    nearest remaining region(s) by the same gap instead, so a starving body's search still moves outward across wide empty land. Sorted by id."""
    found: Dict[str, Any] = {r.id: r for r in start}
    frontier = list(found.values())
    for ring in range(rings):
        nxt = _within_gap(state, found, frontier, gap)
        if not nxt and reach_from is not None and ring >= reach_from:
            nxt = _nearest_remaining(state, found, frontier or list(found.values()))
        found.update(nxt)
        frontier = list(nxt.values())
    return [found[k] for k in sorted(found)]


def _in_regions(regions: List[Any], tile: Tuple[float, float]) -> bool:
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


def _overlaps(cell: Cell, side: int, allowed: Any) -> bool:
    return any(allowed((x, y)) for y in range(cell[1] * side, cell[1] * side + side) for x in range(cell[0] * side, cell[0] * side + side))


def _centred(union: List[Any], cells: Set[Cell], allowed: Any, side: int) -> Set[Cell]:
    """The cells of a tier. A cell whose CENTRE the tier's area holds (designer ruling, honest mark: a cell that crosses an edge belongs to the tier that holds its centre; its snap is taken within the cell), and
    a cell whose centre lies in NO region of the body's search area (``union``: the regions of every tier, so a centre in a gap AND a centre in a region this body can never search both count; designer rulings a-gap
    ade33dda and the UNCOVERED seeds 4 and 6, 2026-12-09) when it overlaps the area: it is a candidate in the lowest tier whose area overlaps it, and its target is the standable tile of cell and area nearest the centre.
    A cell centred in a region of the search area belongs only to that region's tiers."""
    return {c for c in cells if allowed(cell_centre(c, side)) or (not _in_regions(union, cell_centre(c, side)) and _overlaps(c, side, allowed))}


def extra_rings(hunger: float, settings: PerceptionSettings) -> int:
    """The rings a hungry body's search adds beyond ``search_region_rings_max`` (owner 2026-12-11, desperation widens the search): none below ``search_widen_hunger_onset``, then one more for every
    ``search_widen_hunger_step`` of hunger, up to ``search_widen_rings_cap``. Read from hunger each time: no state, no RNG."""
    if hunger < settings.search_widen_hunger_onset:
        return 0
    return min(settings.search_widen_rings_cap, 1 + int((hunger - settings.search_widen_hunger_onset) // settings.search_widen_hunger_step))


def _total_rings(entity: Any, settings: PerceptionSettings) -> int:
    return settings.search_region_rings_max + extra_rings(float(entity.biological.hunger), settings)


def _area_regions(state: Any, entity: Any, settings: PerceptionSettings) -> List[Any]:
    """The regions of the body's whole search area: the start regions (``_search_start``; a homed body: those of its home) widened by ``search_region_rings_max`` rings plus the body's ``extra_rings``. Empty when the world has no region."""
    nav = entity.navigation
    here = (float(nav.position[0]), float(nav.position[1]))
    points = ((float(nav.home_position[0]), float(nav.home_position[1])), here) if _homed(entity) else (here,)
    start = _search_start(state, entity, settings, *points)
    return [] if not start else _ring_regions(state, start, _total_rings(entity, settings), settings.search_ring_gap_tiles, settings.search_region_rings_max)


def _region_tier(state: Any, start: List[Any], rings: int, total: int, settings: PerceptionSettings) -> Tuple[Set[Cell], Any]:
    wide = _ring_regions(state, start, rings, settings.search_ring_gap_tiles, settings.search_region_rings_max)
    union = _ring_regions(state, start, total, settings.search_ring_gap_tiles, settings.search_region_rings_max)

    def in_area(tile: Any) -> bool:
        return _in_regions(wide, tile)

    return (_centred(union, _cells_over([_bounds(r) for r in wide], settings.search_cell_tiles), in_area, settings.search_cell_tiles), in_area)


def _homed_tiers(state: Any, entity: Any, settings: PerceptionSettings) -> List[Tuple[Set[Cell], Any]]:
    nav = entity.navigation
    hx, hy, leash = float(nav.home_position[0]), float(nav.home_position[1]), float(nav.leash_radius)

    def in_range(tile: Cell) -> bool:
        return abs(tile[0] - hx) + abs(tile[1] - hy) <= leash

    box = (int(math.floor(hx - leash)), int(math.floor(hy - leash)), int(math.ceil(hx + leash)), int(math.ceil(hy + leash)))
    tiers: List[Tuple[Set[Cell], Any]] = [(_centred(_area_regions(state, entity, settings), _cells_over([box], settings.search_cell_tiles), in_range, settings.search_cell_tiles), in_range)]
    total = _total_rings(entity, settings)
    if entity_hunger_is_pressing(entity) and total > 0:   # owner Q-S1 (designer: pressing hunger, the escalation onset, not the starving line): a homed body widens once its range is searched out, farther as it starves
        start = _search_start(state, entity, settings, (hx, hy), (float(nav.position[0]), float(nav.position[1])))
        if start:
            tiers.extend(_region_tier(state, start, ring, total, settings) for ring in range(max(settings.search_region_rings_max, 1), total + 1))
    return tiers


def area_tiers(state: Any, entity: Any, settings: PerceptionSettings) -> List[Tuple[Set[Cell], Any]]:
    """The search tiers, nearest first: each is (candidate cells, allowed(tile) predicate). Empty when the world has no region to search in."""
    if _homed(entity):
        return _homed_tiers(state, entity, settings)
    start = _search_start(state, entity, settings, (float(entity.navigation.position[0]), float(entity.navigation.position[1])))
    if not start:
        return []
    total = _total_rings(entity, settings)
    return [_region_tier(state, start, ring, total, settings) for ring in range(total + 1)]


def next_search_target(state: Any, entity: Any, settings: PerceptionSettings, rank: Optional[Callable[[Cell], Any]] = None,
                       usable: Optional[Callable[[Tuple[float, float]], bool]] = None) -> Optional[Tuple[Optional[Tuple[float, float]], bool]]:
    """The nearest unswept cell's target (``rank`` orders the cells of a tier another way; a target ``usable`` refuses is passed over). Returns (target, False) when one is found, (None, True) when every cell of every tier is swept (SEARCHED_OUT), None when the world has no region to search in.
    Nearest = Manhattan from the body to the cell's centre, ties by (cy, cx); a cell with no standable tile in the area counts as swept. Inside a tier a body no town can feed takes the town cells last (``_town_cells_last``)."""
    tiers = area_tiers(state, entity, settings)
    if not tiers:
        return None
    side, now, forget = settings.search_cell_tiles, int(state.tick), settings.search_cell_forget_ticks
    spatial = entity.cognition.memory.spatial
    px, py = float(entity.navigation.position[0]), float(entity.navigation.position[1])
    order = _town_cells_last(state, entity, settings, rank or (lambda c: (abs(cell_centre(c, side)[0] - px) + abs(cell_centre(c, side)[1] - py), c[1], c[0])))
    for cells, allowed in tiers:
        for cell in sorted(cells, key=order):
            if is_swept(spatial, cell, now, forget):
                continue
            target = snapped_target(state, cell, side, allowed)
            if target is not None and (usable is None or usable((float(target[0]), float(target[1])))):
                return ((float(target[0]), float(target[1])), False)
    return (None, True)


def next_cell_in_region(state: Any, entity: Any, settings: PerceptionSettings, region_id: str) -> Optional[Tuple[float, float]]:
    """The target of the nearest unswept cell that has a standable tile in ``region_id`` (M1 item 4 S3: a look in a told region stays inside
    it), or None when every such cell is swept."""
    region = state.regions.get(region_id)
    if region is None:
        return None
    side, now, forget = settings.search_cell_tiles, int(state.tick), settings.search_cell_forget_ticks
    px, py = float(entity.navigation.position[0]), float(entity.navigation.position[1])
    spatial = entity.cognition.memory.spatial
    for cell in sorted(_cells_over([_bounds(region)], side), key=lambda c: (abs(cell_centre(c, side)[0] - px) + abs(cell_centre(c, side)[1] - py), c[1], c[0])):
        if is_swept(spatial, cell, now, forget):
            continue
        target = snapped_target(state, cell, side, _within_region(state, region_id))
        if target is not None:
            return (float(target[0]), float(target[1]))
    return None


def _within_region(state: Any, region_id: str) -> Any:
    def inside(tile: Any) -> bool:
        region = SpatialQueryService.get_region_at(state, (float(tile[0]), float(tile[1])))
        return region is not None and region.id == region_id
    return inside


def looking_regions(spatial: SpatialMemory) -> Tuple[str, ...]:
    """The told regions the body is looking in now, sorted."""
    return tuple(sorted({r.region_id for r in spatial.area_searches.values() if r.looking()}))


def _area_marks(state: Any, entity: Any, spatial: SpatialMemory, settings: PerceptionSettings) -> Dict[Cell, int]:
    """The cell a body looking in a told region stands in, when it is within ``search_mark_tiles`` of that cell's in-region target."""
    now, side = int(state.tick), settings.search_cell_tiles
    px, py = float(entity.navigation.position[0]), float(entity.navigation.position[1])
    here = cell_of((px, py), side)
    if is_swept(spatial, here, now, settings.search_cell_forget_ticks):
        return {}
    for region_id in looking_regions(spatial):
        snap = snapped_target(state, here, side, _within_region(state, region_id))
        if snap is not None and abs(px - snap[0]) + abs(py - snap[1]) <= settings.search_mark_tiles:
            return {here: now}
    return {}


def _tier_swept(state: Any, cells: Set[Cell], allowed: Any, spatial: SpatialMemory, settings: PerceptionSettings) -> bool:
    """True when every cell of a tier is swept (unexpired) or has no standable tile in the area (the same 'counts as swept' rule ``next_search_target`` uses)."""
    side, now, forget = settings.search_cell_tiles, int(state.tick), settings.search_cell_forget_ticks
    return all(is_swept(spatial, cell, now, forget) or snapped_target(state, cell, side, allowed) is None for cell in cells)


LOOK_LOWER_TIERS_SWEPT = "lower_tiers_swept"
LOOK_WAIT_SPENT = "wait_spent"


def look_open_reason(state: Any, entity: Any, settings: PerceptionSettings, point: Tuple[float, float], tiers: Optional[List[Tuple[Set[Cell], Any]]] = None) -> Optional[str]:
    """Look near before far, bounded (designer rulings 7ed44ebc and the look-wait bound, 2026-12-09; owner #1045 7540188284). A LOOK step's target (SEEK_WORK's town centre, rule 0's settlement place) is placed in the body's
    search tiers like a cell: its tier k is the lowest tier whose area holds ``point``. It opens (the reason string, for the observer's info row) when every cell of the tiers below k is swept (``lower_tiers_swept``), OR the body
    holds at least ``search_look_wait_cells`` unexpired marks in the tiers below k (``wait_spent``); a point in no tier waits (None). Tier 0 is always open. Within a tier the look steps still come first (the step order). A world with no
    region to search in has no tiers, so there is nothing nearer to search: open as ``lower_tiers_swept``. Only probe-passing marks exist (a TOO_DARK body writes none), so a dark body's wait does not shrink. ``tiers`` may be passed when
    the caller has them. Read-only, no RNG, no state."""
    tiers = area_tiers(state, entity, settings) if tiers is None else tiers
    if not tiers:
        return LOOK_LOWER_TIERS_SWEPT
    k = next((i for i, (_, allowed) in enumerate(tiers) if allowed(point)), None)
    if k is None:
        return None
    spatial = entity.cognition.memory.spatial
    if all(_tier_swept(state, cells, allowed, spatial, settings) for cells, allowed in tiers[:k]):
        return LOOK_LOWER_TIERS_SWEPT
    lower = set().union(*(cells for cells, _ in tiers[:k]))
    now, forget = int(state.tick), settings.search_cell_forget_ticks
    held = sum(1 for cell in lower if is_swept(spatial, cell, now, forget))
    return LOOK_WAIT_SPENT if held >= settings.search_look_wait_cells else None


def look_open(state: Any, entity: Any, settings: PerceptionSettings, point: Tuple[float, float], tiers: Optional[List[Tuple[Set[Cell], Any]]] = None) -> bool:
    """True when a look target opens (``look_open_reason`` is not None)."""
    return look_open_reason(state, entity, settings, point, tiers) is not None


def cell_target(state: Any, entity: Any, settings: PerceptionSettings, cell: Cell) -> Optional[Cell]:
    """The tile the body would walk to for ``cell`` (the snap inside the first tier that holds the cell), or None when no tier has a standable tile there. The mark pass measures arrival against THIS tile."""
    for cells, allowed in area_tiers(state, entity, settings):
        if cell in cells:
            target = snapped_target(state, cell, settings.search_cell_tiles, allowed)
            if target is not None:
                return target
    return None


def cell_is_swept_at_read(spatial: SpatialMemory, pos: Tuple[float, float], now: int, settings: PerceptionSettings) -> bool:
    """True when the cell holding ``pos`` is swept and unexpired (a look step stays closed while its cell is)."""
    return is_swept(spatial, cell_of(pos, settings.search_cell_tiles), now, settings.search_cell_forget_ticks)


def hunger_project_active(entity: Any) -> bool:
    """True when the body's current project is an ACTIVE hunger project."""
    strat = entity.strategic
    current = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
    return (current is not None and str(getattr(current.kind, "value", current.kind)) == "hunger"
            and str(getattr(current.status, "value", current.status)).lower() == "active")


def walks_cells(entity: Any) -> bool:
    """True when the body's walk sweeps the cells it passes: an ACTIVE hunger project, or a current errand whose act says so. Never a ``moving`` target alone: a walk after a moving listener must not hide
    cells from the food search."""
    return hunger_project_active(entity) or walking_errand(entity) is not None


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


def _piece_corner_within(cell: Cell, side: int, regions: List[Any], target: Cell, bound: float) -> bool:
    """True when, for every piece of the cell (the cell's tiles inside one region's rectangle), the piece's far corner is within ``bound`` (Manhattan) of ``target``."""
    cx0, cy0 = cell[0] * side, cell[1] * side
    for x0, y0, x1, y1 in (_bounds(r) for r in regions):
        px0, py0, px1, py1 = max(cx0, x0), max(cy0, y0), min(cx0 + side - 1, x1), min(cy0 + side - 1, y1)
        if px0 > px1 or py0 > py1:
            continue
        if max(abs(x - target[0]) + abs(y - target[1]) for x in (px0, px1) for y in (py0, py1)) > bound:
            return False
    return True


def is_partial_mark(state: Any, entity: Any, settings: PerceptionSettings, cell: Cell) -> bool:
    """True when ``cell`` can only be marked approximately (an observer info count, PARTIAL). A cell centred in the search area: its snap lies farther than ``search_mark_tiles`` from the centre (walls). A cell targeted
    off-centre (its centre is in no region of the search area, designer ruling 2026-12-09): some piece of it (the cell inside one area region's rectangle) has a far corner farther than DEFAULT_RADIUS - ``search_mark_tiles``
    from the target, so the mark cannot promise the whole piece. The mark is still written (liveness); a food miss in such a cell is PARTIAL_MISS, information."""
    cx, cy = cell_centre(cell, settings.search_cell_tiles)
    snap = cell_target(state, entity, settings, cell)
    if snap is None:
        return False
    union = _area_regions(state, entity, settings)
    if _in_regions(union, (cx, cy)):
        return abs(snap[0] - cx) + abs(snap[1] - cy) > settings.search_mark_tiles
    return not _piece_corner_within(cell, settings.search_cell_tiles, union, snap, DEFAULT_RADIUS - settings.search_mark_tiles)


def _proximity_mark(state: Any, entity: Any, spatial: SpatialMemory, settings: PerceptionSettings) -> Dict[Cell, int]:
    """The cell the body stands in, marked when it is within ``search_mark_tiles`` of the cell centre or of its snapped target."""
    now, side = int(state.tick), settings.search_cell_tiles
    px, py = float(entity.navigation.position[0]), float(entity.navigation.position[1])
    here = cell_of((px, py), side)
    if is_swept(spatial, here, now, settings.search_cell_forget_ticks):
        return {}
    cx, cy = cell_centre(here, side)
    if abs(px - cx) + abs(py - cy) <= settings.search_mark_tiles:
        return {here: now}
    snap = cell_target(state, entity, settings, here)
    if snap is not None and abs(px - snap[0]) + abs(py - snap[1]) <= settings.search_mark_tiles:
        return {here: now}
    return {}


def _arrival_marks(state: Any, entity: Any, spatial: SpatialMemory, settings: PerceptionSettings, settlement_positions: Iterable[Tuple[float, float]]) -> Dict[Cell, int]:
    """The arrival marks: the town centre within RETREAT_ARRIVAL_RADIUS, a known settlement place within one tile."""
    now, side, forget = int(state.tick), settings.search_cell_tiles, settings.search_cell_forget_ticks
    px, py = float(entity.navigation.position[0]), float(entity.navigation.position[1])
    out: Dict[Cell, int] = {}
    if state.town_center is not None:
        tc = (float(state.town_center[0]), float(state.town_center[1]))
        if abs(px - tc[0]) + abs(py - tc[1]) <= RETREAT_ARRIVAL_RADIUS:
            out[cell_of(tc, side)] = now
    for pos in settlement_positions:
        if abs(px - pos[0]) + abs(py - pos[1]) <= 1.0:
            out[cell_of(pos, side)] = now
    return {cell: tick for cell, tick in out.items() if not is_swept(spatial, cell, now, forget)}


def marks_for(state: Any, entity: Any, spatial: SpatialMemory, records: Iterable[NavigationExperience], settings: PerceptionSettings, settlement_positions: Iterable[Tuple[float, float]], *, perceived_now: bool, night_sight: bool = False, area_sight: bool = False) -> Dict[Cell, int]:  # noqa: PLR0913 - a pure read of the state, the body, its memory, its experiences, the settings, the known settlement places and how the body perceived this tick; one caller
    """The cells this body marks swept this tick: give-up marks (gated on the RECORD's need purpose), and, for a body that ``walks_cells``, the proximity mark (within ``search_mark_tiles`` of
    the cell centre or of its snapped target, and ONLY on a tick on which this body's place perception ran: ``perceived_now``, required: the caller says whether the body perceived places this tick; a mark must mean "I perceived this cell") and, on a hunger project only, the arrival marks (the town
    centre within RETREAT_ARRIVAL_RADIUS, a known settlement place within one tile). A wanderer with no need project or ground errand marks nothing but give-ups."""
    marks = _giveup_marks(records, spatial, int(state.tick), settings)
    if area_sight and entity.navigation.lodged_in is None:
        marks.update(_area_marks(state, entity, spatial, settings))
    if not walks_cells(entity) or entity.navigation.lodged_in is not None:   # a lodger perceives and arrives nowhere (the places readers return nothing for it), so it sweeps nothing: no proximity or arrival mark
        return marks
    if perceived_now:
        swept = _proximity_mark(state, entity, spatial, settings)
        if night_sight:   # a night search sees only ``search_night_reach_tiles``: its mark is backdated so it expires after ``search_night_mark_forget_ticks`` and the cell is looked at again soon
            swept = {cell: tick - (settings.search_cell_forget_ticks - settings.search_night_mark_forget_ticks) for cell, tick in swept.items()}
        marks.update(swept)
    if hunger_project_active(entity):
        marks.update(_arrival_marks(state, entity, spatial, settings, settlement_positions))
    return marks


def with_marks(spatial: SpatialMemory, marks: Dict[Cell, int], now: int, settings: PerceptionSettings) -> SpatialMemory:
    """``spatial`` with ``marks`` written, expired marks pruned and the bound ``search_cells_max`` kept (the oldest tick goes first, ties by the smaller cell; a mark written now is never the one dropped, or a backdated night mark would be lost in its own write). Returns ``spatial`` itself when nothing changes."""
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
        keep = sorted(merged, key=lambda c: (c in marks, merged[c], c))[len(merged) - settings.search_cells_max:]   # ascending (tick, cell): the front is evicted
        merged = {c: merged[c] for c in keep}
    return replace(spatial, swept_cells=merged)
