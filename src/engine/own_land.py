"""A territorial body's own land (TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND): the one place that answers "is this on my land?" and "does my land feed me?", and the move rule.

Who has a land: a body with a home, a territory drive above zero and a radius for its species' size word. All three are data; no kind is named. Distances are Manhattan, as the other reach tests.
Reads only, except that ``after_meal`` RETURNS the writes of an accepted meal; the transfer resolution applies them."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from src.content.common_knowledge_seed import warmed_catalog
from src.content.own_land_settings import own_land_settings
from src.content.perception_settings import perception_settings
from src.core.arrival import has_arrived
from src.core.species import species_of
from src.core.strategic import GoalKind, ProjectEnd
from src.core.updates import NavigationUpdate
from src.domains.world_emergence.schema import WorldEvent, WorldEventCategory
from src.engine.known_places import is_settlement
from src.engine.spatial_query import SpatialQueryService
from src.world.motivation.pressure_resolver import drive_level

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import ProjectState

Position = Tuple[float, float]
LAND_NOT_FEEDING = "land_not_feeding"


def territory_drive(body: "EntityState") -> float:
    """The body's territory drive (0 to 1), from its drive profile: the one it carries (births and the spawner write it), else its archetype's (a compiled body carries only the archetype)."""
    catalog = warmed_catalog()
    properties = body.identity.properties or {}
    profile_id = properties.get("drive_profile_id")
    if not profile_id:
        archetype = catalog.entity_archetypes.get(properties.get("archetype_id") or "")
        profile_id = getattr(archetype, "drive_profile", None)
    profile = catalog.drive_profiles.get(profile_id) if profile_id else None
    return drive_level(profile.drives.get("territory")) if profile is not None else 0.0


def land_of(body: "EntityState") -> Optional[Tuple[Position, int]]:
    """(home, radius) of the body's own land, or None when it has none."""
    home = body.navigation.home_position
    if home is None or territory_drive(body) <= 0.0:
        return None
    species = warmed_catalog().species.get(species_of(body))
    radius = own_land_settings().radius_tiles.get(getattr(species, "home_range", None) or "")
    return None if radius is None else (home, radius)


def _within(position: Position, home: Position, radius: int) -> bool:
    return abs(position[0] - home[0]) + abs(position[1] - home[1]) <= radius


def is_on_own_land(body: "EntityState", position: Position) -> bool:
    """True on the body's own land, its edge included; False for a body without one."""
    land = land_of(body)
    return land is not None and _within(position, land[0], land[1])


def land_feeds(body: "EntityState", tick: int) -> bool:
    """True while the last meal on the land is younger than the leave-after time. A home given at the world's start has no tick: it counts from 0."""
    return tick - (body.navigation.home_fed_tick or 0) < own_land_settings().leave_after_ticks


def aim_point(body: "EntityState", tick: int) -> Optional[Position]:
    """The point of the rounds the body makes for in this period: one of the fixed points on the ring around home. Nothing is stored or drawn: it follows from the tick, the body's id and its home."""
    land = land_of(body)
    if land is None:
        return None
    (hx, hy), radius = land
    settings = own_land_settings()
    ring = radius * settings.ring_share_numerator // settings.ring_share_denominator
    if ring == 0:
        return (hx, hy)
    index = (tick // settings.point_period_ticks + body.id) % settings.rounds_points
    side, step = divmod(index * 4 * ring // settings.rounds_points, ring)  # a walk around the diamond |dx|+|dy| = ring, in whole tiles
    dx, dy = ((ring - step, step), (-step, ring - step), (step - ring, -step), (step, step - ring))[side]
    return (hx + dx, hy + dy)


def walk_ended(body: "EntityState", project: "ProjectState") -> bool:
    """True when an own-land project's walk has arrived at the point its objective records (the structural arrival the walk itself uses)."""
    if project.kind != GoalKind.OWN_LAND:
        return False
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    target = None if objective is None else objective.target_position
    return target is not None and has_arrived(body.navigation.position, target)


def point_reached_this_period(body: "EntityState", point: Position, tick: int) -> bool:
    """True when an own-land walk to ``point`` has arrived since the current period of the rounds began: that point is done until the next one."""
    period = own_land_settings().point_period_ticks
    began = (tick // period) * period
    return any(p.kind == GoalKind.OWN_LAND and p.ended_by == ProjectEnd.ARRIVED and p.ended_tick is not None and p.ended_tick >= began
               and any(o.target_position == point for o in p.objectives) for p in body.strategic.projects.values())


def after_meal(state: "AuthoritativeState", body: "EntityState", position: Position) -> Optional[Tuple[NavigationUpdate, Optional[WorldEvent]]]:
    """What an accepted meal eaten at ``position`` writes, or None.

    On the land: the land has fed the body now. Off it, once the land no longer feeds the body and outside a settlement: the meal's place is the new home, with its event. A home never goes unset."""
    land = land_of(body)
    if land is None:
        return None
    home, radius = land
    if _within(position, home, radius):
        return NavigationUpdate(home_fed_tick_set=state.tick), None
    if land_feeds(body, state.tick):
        return None
    region = SpatialQueryService.get_region_at(state, position)
    if region is not None and is_settlement(region, perception_settings()):
        return None
    moved = WorldEvent(
        category=WorldEventCategory.HOME_MOVED, tick=state.tick, region_id=None if region is None else region.id, subject=str(body.id),
        payload={"old_x": float(home[0]), "old_y": float(home[1]), "new_x": float(position[0]), "new_y": float(position[1]), "reason": LAND_NOT_FEEDING},
    )
    return NavigationUpdate(home_position_set=(position[0], position[1]), home_fed_tick_set=state.tick), moved
