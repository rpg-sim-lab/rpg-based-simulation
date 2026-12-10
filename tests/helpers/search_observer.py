"""The SEARCH liveness counters (S2a; owner #1045 7539283229 and 7539420806): STUCK and SLOW_SEARCH, and the info counts of the typed SEARCH closes. STUCK and SLOW_SEARCH are computed in the tests (the liveness
walks), not in src; this module is where they live so the walks and the night-crossing checks count the same way.

A tick is ``open`` (SEARCH may walk), ``too_dark`` or ``no_searchable_food`` (SEARCH closed by its typed reason). The gap since the last mark advances on OPEN ticks only: a closed tick neither advances nor resets it, so a body held
by the dark is not counted as stalled. STUCK (hard bar 0): the gap reached ``search_stuck_ticks``. SLOW_SEARCH (info): it reached ``search_stall_ticks``; one count per gap."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Tuple

OPEN = "open"
TOO_DARK = "too_dark"
NO_SEARCHABLE_FOOD = "no_searchable_food"
CLOSED_STATES = (TOO_DARK, NO_SEARCHABLE_FOOD)


@dataclass(frozen=True)
class SearchTick:
    """One tick of one body: the SEARCH state it was in and whether a mark was written on it."""
    state: str
    marked: bool = False


@dataclass(frozen=True)
class SearchCounts:
    """STUCK (hard 0), SLOW_SEARCH (info) and the tick counts per SEARCH state of one body."""

    slow: int
    stuck: int
    too_dark_ticks: int
    no_searchable_food_ticks: int
    open_ticks: int


def search_counts(ticks: Iterable[SearchTick], *, stall: int, stuck: int) -> SearchCounts:
    """STUCK and SLOW_SEARCH over one body's ticks, skipping closed ticks, plus the closed-tick counts."""
    gap, slow, stuck_n, counts = 0, 0, 0, Counter()
    slow_seen = stuck_seen = False
    for t in ticks:
        counts[t.state] += 1
        if t.marked:
            gap, slow_seen, stuck_seen = 0, False, False
            continue
        if t.state != OPEN:
            continue
        gap += 1
        if gap >= stall and not slow_seen:
            slow, slow_seen = slow + 1, True
        if gap >= stuck and not stuck_seen:
            stuck_n, stuck_seen = stuck_n + 1, True
    return SearchCounts(slow, stuck_n, counts[TOO_DARK], counts[NO_SEARCHABLE_FOOD], counts[OPEN])


def closed_counts(rows: Iterable[Tuple[str, str, str]]) -> Dict[Tuple[str, str, str], int]:
    """The info counts of the typed closes: rows are (world, kind, state); returns {(world, kind, state): ticks} for TOO_DARK (per world and kind) and NO_SEARCHABLE_FOOD (per kind, kept per world too)."""
    return dict(Counter(row for row in rows if row[2] in CLOSED_STATES))


def no_profile_rows(rows: Iterable[Tuple[str, str, str]], has_profile: Any) -> Tuple[Tuple[str, str], ...]:
    """The named row "no sense profile": the (world, kind) pairs that were closed NO_SEARCHABLE_FOOD and whose kind has no sense profile (``has_profile(kind)`` is False). Such a body never passes silently."""
    return tuple(sorted({(w, k) for w, k, s in rows if s == NO_SEARCHABLE_FOOD and not has_profile(k)}))
