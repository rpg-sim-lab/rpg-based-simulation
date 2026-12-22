"""
Response schemas for src/api/server.py inline routes.

TypedDict classes are used as response_model= targets for the 4 highest-risk
engine_manager routes. Dict[str, Any] is used as a typed placeholder for
the remaining 9 actionable inline routes.

Do not use strict Pydantic validation here until the actual response shapes
are fully contract-tested (tracked in open_audit_findings_backlog §1G).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from typing_extensions import TypedDict


class WorldStateResponse(TypedDict, total=False):
    """Shape for /api/v1/state (engine_manager.get_state())."""
    tick: int
    status: str
    entity_count: int
    region_count: int
    metadata: Dict[str, Any]


class EntityPageResponse(TypedDict, total=False):
    """Shape for /api/v1/entities (engine_manager.get_entities_paged())."""
    entities: List[Dict[str, Any]]
    total: int
    offset: int
    limit: int


class EntityDetailResponse(TypedDict, total=False):
    """Shape for /api/v1/entities/{entity_id} (engine_manager.get_entity())."""
    id: int
    name: str
    attributes: Dict[str, Any]
    metadata: Dict[str, Any]


class PlaceTiles(TypedDict):
    """The tiles a place covers, as one rectangle: its footprint, or the single tile it stands on."""
    x: int
    y: int
    width: int
    height: int


class PlaceReadModel(TypedDict):
    """One place (town, den, ruin, named site) as the Live Map reads it, through `StatePresenter.present_place` (D69): never the raw `PlaceState`.

    `location_id`, `name`, `location_type`, `x`, `y` and `region_id` are the fields the frontend's `Location` type already declares; `owner` and
    `tiles` are the place's own sovereignty and extent."""
    location_id: str
    name: str
    location_type: str
    x: int
    y: int
    region_id: str
    owner: Optional[str]
    tiles: PlaceTiles



class GuildMembershipView(TypedDict):
    """One membership record of a guild (item 8 stage 8b). Ids, ticks and closed_by are strings; closed_by and left_tick are None while the record is open."""
    entity_id: str
    joined_tick: str
    left_tick: Optional[str]
    closed_by: Optional[str]


class GuildView(TypedDict):
    """One guild: its hall ids and every membership record it ever held, sorted."""
    guild_id: str
    name: str
    building_ids: List[str]
    founded_tick: str
    open_member_ids: List[str]
    memberships: List[GuildMembershipView]
