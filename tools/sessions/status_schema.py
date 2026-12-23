#!/usr/bin/env python3
"""The one definition of status-line states, kinds and their legal pairs (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS).

A later run-record state field imports `STATES` from here; there is no second copy.
"""
from __future__ import annotations

STATES = ("ok", "question", "waiting_host", "blocked", "failed", "stalled", "died", "stopped", "done")

LEGAL_PAIRS: dict[str, frozenset[str]] = {
    "status": frozenset(STATES) - {"question"},
    "question": frozenset({"question", "blocked"}),
    "finding": frozenset({"ok", "blocked", "failed", "done"}),
    "owner_flag": frozenset({"question", "blocked"}),
}


def check_pair(kind: str, state: str) -> None:
    """Raise ValueError unless `state` is legal for `kind`."""
    if kind not in LEGAL_PAIRS:
        raise ValueError(f"unknown kind {kind!r}; expected one of {sorted(LEGAL_PAIRS)}")
    if state not in LEGAL_PAIRS[kind]:
        raise ValueError(f"state {state!r} is not legal for kind {kind!r}; expected one of {sorted(LEGAL_PAIRS[kind])}")
