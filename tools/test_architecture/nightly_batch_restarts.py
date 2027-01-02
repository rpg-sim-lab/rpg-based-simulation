"""Bodies of one run that began the same act on the same target and had it stopped three times in a row. No ``src`` import.

The review record says when each body's action begins and ends and what it is at; the ``action_stopped`` event says that an end was a stop, and why. An
action that ends without that event ran to its end, and it ends the row, as another act does. A body is counted once per act and per what stopped it the third
time. Summary: ``{"groups": [[act, stopped by, bodies], ...]}``, sorted; ``{"not_read"}`` for a record that does not carry actions.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Set, Tuple

EVENT_TYPE = "action_stopped"
IN_A_ROW = 3

# ``Any`` below: rows of the record and of the event file, a serialization boundary
Attempt = Tuple[Any, ...]


def _attempt(action: Mapping[str, Any]) -> Attempt:
    """What is the same in two tries of one act: its row, what of it and its target."""
    target = action.get("target") or {}
    return (action["action"], action.get("what"), target.get("sort"), target.get("number"))


class _Rows:
    def __init__(self, reasons: Mapping[Tuple[int, int], str]) -> None:
        self.reasons = reasons
        self.running: Dict[int, Mapping[str, Any]] = {}
        self.row: Dict[int, Tuple[Attempt, int]] = {}
        self.found: Dict[Tuple[str, str], Set[int]] = {}

    def change(self, tick: int, eid: int, action: Optional[Mapping[str, Any]]) -> None:
        before = self.running.pop(eid, None)
        if action is not None:
            self.running[eid] = action
        if before is not None and before != action:
            self._ended(tick, eid, before)

    def _ended(self, tick: int, eid: int, action: Mapping[str, Any]) -> None:
        reason = self.reasons.get((tick, eid))
        if reason is None:
            self.row.pop(eid, None)
            return
        attempt = _attempt(action)
        last, count = self.row.get(eid, (attempt, 0))
        count = count + 1 if last == attempt else 1
        self.row[eid] = (attempt, count)
        if count >= IN_A_ROW:
            self.found.setdefault((action["action"], reason), set()).add(eid)


def count(rows: Iterable[Mapping[str, Any]], events: Iterable[Mapping[str, Any]]) -> Dict[str, Any]:
    """The block the module docstring describes, from the record's rows and the run's ``action_stopped`` events."""
    state = _Rows({(event["tick"], event["entity_id"]): event["payload"]["reason"] for event in events})
    carried = False
    for row in rows:
        if row["type"] not in ("key", "tick"):
            continue
        for eid, fields in row["bodies"].items():
            if "action" in fields:
                carried = True
                state.change(row["t"], int(eid), fields["action"])
    if not carried:
        return {"not_read": "the record does not carry actions"}
    return {"groups": [[act, reason, len(bodies)] for (act, reason), bodies in sorted(state.found.items())]}


def read_rows(path: Path) -> Iterable[Mapping[str, Any]]:
    """The record's rows, one by one."""
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            yield json.loads(line)


def of_cells(blocks: List[Mapping[str, Any]]) -> List[Tuple[str, str, int]]:
    """The runs' blocks added together as ``(act, stopped by, bodies)``, most bodies first."""
    total: Dict[Tuple[str, str], int] = {}
    for block in blocks:
        for act, reason, bodies in block["groups"]:
            total[(act, reason)] = total.get((act, reason), 0) + bodies
    return sorted(((act, reason, bodies) for (act, reason), bodies in total.items()), key=lambda row: (-row[2], row[0], row[1]))
