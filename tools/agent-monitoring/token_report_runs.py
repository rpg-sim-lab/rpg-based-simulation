"""Headless run records, read for attribution: which session id belongs to which role, slot, ticket and phase.

The records are written by the headless supervisor at `<git-common-dir>/session-roles/_runs/<ticket>/<run_id>/run.json`
(TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE). Only the named keys are read; a record that is not
readable or lacks one of them is skipped. Nothing is written.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

_KEYS = ("run_id", "session_id", "seat", "role", "ticket_id", "phase")


@dataclass(frozen=True)
class HeadlessRun:
    """One worker run, as far as attribution needs it."""

    run_id: str
    session_id: str
    seat: str  # the slot
    role: str
    ticket_id: str
    phase: str


def load_runs(runs_dir: Path) -> Dict[str, HeadlessRun]:
    """Runs by session id; empty when there is no record directory."""
    found: Dict[str, HeadlessRun] = {}
    for path in sorted(runs_dir.glob("*/*/run.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            values = {key: raw[key] for key in _KEYS}
        except (OSError, ValueError, TypeError, KeyError):
            continue
        if all(isinstance(value, str) and value for value in values.values()):
            found[values["session_id"]] = HeadlessRun(**values)
    return found
