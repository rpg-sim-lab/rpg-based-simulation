"""World-contained tactical destinations for retreat and stalemate-break wandering.

Pure functions: they read the state and the entity and return a destination or ``None``.
They never mutate state; the caller turns the result into a ``NavigationUpdate``.

Governing Rules (docs/world_rules/space-environment/): MOV-01 (a destination must be valid),
LOC-01 / LOC-03 (containment is a real relationship, a point outside the world is outside
the declared spatial model), MOV-03 (holding position is a legitimate outcome).

A flight or wander point lies inside ``world_extent`` and, for a body with a home range, inside that range. Regions contain neither.

Retreat and wander are different semantics and deliberately do not share a derivation.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Iterable, Optional, Tuple

from src.core.enums import Domain
from src.core.region_resolution import is_inside_world, world_extent
from src.core.standable_tile import static_obstruction
from src.engine.rpg_depth import LeashService
from src.platform.rng import DeterministicRNG
from src.strategy.destination_suppression import propose_target

if TYPE_CHECKING:
    from src.core.navigation_purpose import TargetPurpose
    from src.core.state import AuthoritativeState, EntityState, RegionState

Position = Tuple[float, float]

# One perception radius (get_neighbor_view radius in TacticalDecisionSystem): a retreating entity
# aims for the point that far beyond itself along the away-vector, so it keeps clear of the
# threat horizon it is reacting to.
RETREAT_STEP = 10.0
# Half-width of the square a stalemate-breaking entity wanders within.
WANDER_RADIUS = 5.0
# How far (in tiles, a square ring) a flight looks around a point it cannot stand on.
OPEN_TILE_SEARCH_RADIUS = 3
_EPSILON = 1e-9


def _manhattan(a: Position, b: Position) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def containing_region(state: "AuthoritativeState", pos: Position) -> Optional["RegionState"]:
    """The region whose bounds contain ``pos``, or None.

    Strict bounds only. ``RegionService.find_region_at`` falls back to the nearest region centre,
    which would call a point outside every region "inside" one; that is exactly the defect here.
    Iterates in sorted id order so overlapping bounds resolve the same way every run.
    """
    px, py = pos
    for region_id in sorted(state.regions):
        region = state.regions[region_id]
        xmin, ymin, xmax, ymax = region.bounds
        if xmin <= px <= xmax and ymin <= py <= ymax:
            return region
    return None


def _clamp_into(bounds: Tuple[float, float, float, float], pos: Position) -> Position:
    xmin, ymin, xmax, ymax = bounds
    return (min(max(pos[0], float(xmin)), float(xmax)), min(max(pos[1], float(ymin)), float(ymax)))


def _away_destination(
    bounds: Tuple[float, float, float, float], here: Position, threat_positions: list[Position], step: float = RETREAT_STEP
) -> Optional[Position]:
    """The point one ``step`` (RETREAT_STEP unless the suppression fallback halves it) directly away from the threats, clamped into ``bounds``.

    None when the threats give no direction (they cancel out) or the clamped point is no farther from the
    nearest threat than the entity already is (cornered).
    """
    away_x = sum(here[0] - p[0] for p in threat_positions)
    away_y = sum(here[1] - p[1] for p in threat_positions)
    norm = math.hypot(away_x, away_y)
    if norm <= _EPSILON:
        return None
    candidate = _clamp_into(
        bounds, (here[0] + away_x / norm * step, here[1] + away_y / norm * step)
    )
    nearest_now = min(_manhattan(here, p) for p in threat_positions)
    nearest_then = min(_manhattan(candidate, p) for p in threat_positions)
    return candidate if nearest_then > nearest_now + _EPSILON else None


def wander_destination(state: "AuthoritativeState", entity: "EntityState") -> Optional[Position]:
    """A seeded point near a stalemate-breaking entity, clamped into the world.

    Returns None when the world declares no extent, the entity is off the world, or the point is outside its home range; the caller then
    holds position rather than inventing a destination.
    """
    here: Position = entity.navigation.position
    extent = world_extent(state)
    if extent is None or not is_inside_world(state, (int(here[0]), int(here[1]))):
        return None
    rng = DeterministicRNG(state.seed)
    dx = (rng.get_float(Domain.TACTICAL, state.tick, entity.id, 0) * 2.0 - 1.0) * WANDER_RADIUS
    dy = (rng.get_float(Domain.TACTICAL, state.tick, entity.id, 1) * 2.0 - 1.0) * WANDER_RADIUS
    point = _clamp_into(extent, (here[0] + dx, here[1] + dy))
    return point if LeashService.way_in_range(entity, point) else None


def _nearest_open_tile(
    state: "AuthoritativeState", point: Position, entity: "EntityState", threat_positions: list[Position]
) -> Optional[Position]:
    """The nearest tile around ``point`` (ring by ring up to OPEN_TILE_SEARCH_RADIUS, ties by position) that can be stood on, is still farther from the nearest threat than the entity is, and is an open way (`_way_is_open`)."""
    here: Position = entity.navigation.position
    ox, oy = int(point[0]), int(point[1])
    nearest_now = min(_manhattan(here, p) for p in threat_positions)
    for radius in range(1, OPEN_TILE_SEARCH_RADIUS + 1):
        ring = sorted(
            (float(x), float(y))
            for x in range(ox - radius, ox + radius + 1)
            for y in range(oy - radius, oy + radius + 1)
            if max(abs(x - ox), abs(y - oy)) == radius
        )
        for tile in ring:
            if (
                static_obstruction((int(tile[0]), int(tile[1])), state) is None
                and min(_manhattan(tile, p) for p in threat_positions) > nearest_now + _EPSILON
                and _way_is_open(entity, tile, threat_positions)
            ):
                return tile
    return None


def _away_flight(
    state: "AuthoritativeState", entity: "EntityState", threat_positions: list[Position], purpose: "TargetPurpose"
) -> Optional[Position]:
    """The point away from the threats, inside the world: the full step, then half; a point that cannot be stood on gives way to the nearest open tile near it whose way is open. Each point must be an
    open way (`_way_is_open`) that `propose_target` accepts. It may be in any region or in none; what the land there holds is not weighed. None when the world declares no extent, the body
    is off the world, no point is farther from the threats (the edge of the world), or every one is refused."""
    extent = world_extent(state)
    here: Position = entity.navigation.position
    if extent is None or not is_inside_world(state, (int(here[0]), int(here[1]))):
        return None  # off the world: clamping into the extent could pull the body toward what hurts it
    for step in (RETREAT_STEP, RETREAT_STEP / 2.0):
        point = _away_destination(extent, here, threat_positions, step)
        if point is not None and static_obstruction((int(point[0]), int(point[1])), state) is not None:
            point = _nearest_open_tile(state, point, entity, threat_positions)
        if point is not None and _way_is_open(entity, point, threat_positions) and propose_target(entity, point, state.tick, purpose) is not None:
            return point
    return None


def _toward_the_threats(here: Position, target: Position, threat_positions: list[Position]) -> bool:
    """True when the way to ``target`` starts toward the threats: its direction opposes the direction away from them (a negative dot product)."""
    away_x = sum(here[0] - p[0] for p in threat_positions)
    away_y = sum(here[1] - p[1] for p in threat_positions)
    return (target[0] - here[0]) * away_x + (target[1] - here[1]) * away_y < -_EPSILON


def _way_is_open(entity: "EntityState", target: Position, threat_positions: list[Position]) -> bool:
    """True when a fleeing body may head for ``target``: it is inside the body's home range (refused, never clamped), and the way there does not start toward a nearest threat.
    With threats on several sides the summed direction away can lead past the closest one, so each of the equally nearest is asked alone."""
    if not LeashService.way_in_range(entity, target):
        return False
    if not threat_positions:
        return True
    here: Position = entity.navigation.position
    nearest = min(_manhattan(here, p) for p in threat_positions)
    return not any(_toward_the_threats(here, target, [p]) for p in threat_positions if _manhattan(here, p) <= nearest + _EPSILON)


def retreat_destination(
    state: "AuthoritativeState",
    entity: "EntityState",
    threats: Iterable["EntityState"],
    purpose: "TargetPurpose",
) -> Optional[Position]:
    """Where a retreating entity should head, or None when no valid destination exists. One order for every body, each candidate through `propose_target` (F2 v2.2a D2, class F: a destination near a
    suppressed give-up anchor is refused): (1) the away point inside the world (`_away_flight`, uses only the threats the caller already perceives and the entity's own position); (2) the centre of the
    entity's own ``strategic.home_region_id`` region, when set and present. Every candidate is inside the entity's home range and none starts toward a nearest threat. None when no candidate exists (no
    threat vector and no home, cornered at the edge of the world, threats on opposite sides) or every one is refused: the caller holds position (MOV-03), never a sentinel coordinate."""
    threat_positions = sorted(t.navigation.position for t in threats)
    if threat_positions:
        away = _away_flight(state, entity, threat_positions, purpose)
        if away is not None:
            return away
    home_id = entity.strategic.home_region_id
    home = state.regions.get(home_id) if home_id else None
    if home is None or not _way_is_open(entity, home.center, threat_positions):
        return None  # fleeing past what hurts is worse than standing
    return propose_target(entity, home.center, state.tick, purpose)
