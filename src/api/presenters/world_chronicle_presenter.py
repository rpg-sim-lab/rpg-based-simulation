"""Shapes the day chronicle store's copies into plain dicts (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES).

Reads stored rows only: no simulation state and no state lock. A cause is settled once in the store, never filled in here, so a past day reads the
same whatever later happens to the corpse.
"""
from __future__ import annotations

from typing import Any, Dict, List

from src.observability.live.chronicle_rows import ChronicleRow
from src.observability.live.chronicle_store import ChronicleDay


def _header(day: ChronicleDay) -> Dict[str, Any]:
    counts: Dict[str, int] = {"death": 0, "birth": 0, "trade": 0}
    for row in day.rows.values():
        counts[row.kind] += 1
    return {
        "day": day.day,
        "covers_from_tick": day.covers_from_tick,
        "source": day.source,
        "row_counts": counts,
        "rows_dropped": dict(day.rows_dropped),
        "listener_errors": day.listener_errors,
    }


def present_row(row: ChronicleRow) -> Dict[str, Any]:
    """One row as a plain dict."""
    return {
        "key": row.key, "tick": row.tick, "seq": row.seq, "kind": row.kind, "body_id": row.body_id, "cause": row.cause,
        "other_body_id": row.other_body_id, "hazard_kind": row.hazard_kind, "parent_ids": list(row.parent_ids), "source": row.source, "side": row.side,
    }


def present_days(days: List[ChronicleDay], days_dropped: int) -> Dict[str, Any]:
    """The held days, oldest first, with their headers."""
    return {"days": [_header(d) for d in days], "days_dropped": days_dropped}


def present_day_page(day: ChronicleDay, offset: int, limit: int) -> Dict[str, Any]:
    """One page of a day's rows in (tick, seq) order."""
    rows = list(day.rows.values())
    return {**_header(day), "offset": offset, "limit": limit, "total": len(rows), "rows": [present_row(r) for r in rows[offset:offset + limit]]}
