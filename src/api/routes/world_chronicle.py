"""Day chronicle routes: the last days' deaths, kills, births and trades, with causes.

GET /api/v1/world-chronicle/days        -- the held days with their headers (the current day is listed with no rows).
GET /api/v1/world-chronicle/days/{day}  -- one day's rows in (tick, seq) order, paged.
Ticket: TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES. Read only.
"""
from __future__ import annotations

from typing import Dict, List, Literal, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.api.dependencies import get_engine_manager
from src.api.presenters.world_chronicle_presenter import present_day_page, present_days

router = APIRouter(tags=["World chronicle"])

MAX_PAGE = 500


class ChronicleRowModel(BaseModel):
    """One death, birth or trade."""

    key: str
    tick: int
    seq: int
    kind: Literal["death", "birth", "trade"]
    body_id: int
    cause: Optional[str] = None
    other_body_id: Optional[int] = None
    hazard_kind: Optional[str] = None
    parent_ids: List[int] = []
    source: Optional[str] = None
    side: Optional[Literal["bought", "sold"]] = None


class ChronicleDayHeader(BaseModel):
    """What a day holds and what the store can say about its coverage."""

    day: int
    covers_from_tick: int
    source: Literal["on", "off"]
    row_counts: Dict[str, int]
    rows_dropped: Dict[str, int]
    listener_errors: int


class ChronicleDaysResponse(BaseModel):
    """The held days, oldest first."""

    days: List[ChronicleDayHeader]
    days_dropped: int


class ChronicleDayPage(ChronicleDayHeader):
    """One page of a day's rows."""

    offset: int
    limit: int
    total: int
    rows: List[ChronicleRowModel]


@router.get("/world-chronicle/days", response_model=ChronicleDaysResponse, summary="Days held by the chronicle")
async def get_chronicle_days() -> ChronicleDaysResponse:
    """The held days, oldest first, each with its header; the current day is listed even with no rows."""
    days, dropped = get_engine_manager().chronicle.days()
    return ChronicleDaysResponse(**present_days(days, dropped))


@router.get("/world-chronicle/days/{day}", response_model=ChronicleDayPage, summary="One day's chronicle rows")
async def get_chronicle_day(day: int, offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=MAX_PAGE)) -> ChronicleDayPage:
    """One page of a held day's rows in (tick, seq) order; 404 when the day is not held."""
    held = get_engine_manager().chronicle.day(day)
    if held is None:
        raise HTTPException(status_code=404, detail=f"Day {day} is not held")
    return ChronicleDayPage(**present_day_page(held, offset, limit))
