"""Did newly merged game logic run at all: level-ups, inheritances and acts by dead bodies, per cell and per world. Listed only, never an alarm.

Standard library only. Every count is read from what the run already records. Missing data is ``{"not_read": why}`` in the cell and "not measured"
in the report, never 0 (TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

from tools.rpg_measure import replay_reader

INHERIT = "INHERIT"
ACTS = ("blows", "meals", "loot", "moves")
NOT_MEASURED = "not measured"


def inheritances(transfers: Mapping[str, int]) -> Dict[str, int]:
    """The run ledger's transfer tally (``group|source kind|result``), the INHERIT rows by result."""
    out = {"accepted": 0, "rejected": 0}
    for key, count in transfers.items():
        _, kind, result = key.split("|")
        if kind == INHERIT:
            out[result] += count
    return out


def _death_ticks(record: Any) -> Dict[int, int]:
    """Body -> the tick it died in. A cause-record row carries the tick after the one that ran; ``DeathRecord``, a blow and a replay record carry that one."""
    return {row["eid"]: row["tick"] - 1 for row in record.of("death") if row["cause"] != "REMOVED"}


def _blows(entity_update: Mapping[str, Any]) -> List[Mapping[str, Any]]:
    return list(entity_update.get("fight_blows") or []) + list((entity_update.get("combat") or {}).get("fight_blows") or [])


def dead_acts(record: Any, run_dir: Path, ticks: int, state: Any) -> Dict[str, Any]:
    """What a body did in a tick after the one it died in: blows and moves from the replay, meals and loot from the cause record.

    The tick of death itself is not counted: no record holds the order inside a tick, so a body may rightly have acted and then died.
    """
    died = _death_ticks(record)
    # both: an old-age death deactivates a body and leaves combat.alive set
    alive = sorted(eid for eid in died if eid in state.entities and state.entities[eid].combat.alive and state.entities[eid].lifecycle.active)
    if alive:
        return {"not_read": f"body {alive[0]} is alive at the end after a death, so what it did afterwards cannot be told apart"}
    try:
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        incomplete = replay_reader.replay_incomplete(manifest)
        if incomplete:
            return {"not_read": incomplete}
        seen, blows, moves = set(), set(), 0
        for tick, update in replay_reader.iter_updates(run_dir):
            seen.add(tick)
            for sid, change in (update.get("entity_updates") or {}).items():
                eid = int(sid)
                if change.get("new_position") and tick > died.get(eid, ticks):
                    moves += 1
                for blow in _blows(change):  # both sides of a blow carry it, so it is held once
                    if blow["tick"] > died.get(blow["attacker_id"], ticks):
                        blows.add((blow["attacker_id"], blow["defender_id"], blow["tick"], blow["damage"]))
    except (OSError, ValueError, KeyError, TypeError, replay_reader.ReplayError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}
    if len(seen) < ticks:
        return {"not_read": f"the replay holds {len(seen)} of {ticks} ticks"}
    after = {kind: sum(1 for row in record.of(kind) if row["tick"] - 1 > died.get(row["eid"], ticks)) for kind in ("meal", "loot")}
    return {"blows": len(blows), "meals": after["meal"], "loot": after["loot"], "moves": moves}


# ---------------------------------------------------------------- report


def _level_ups(cell: Mapping[str, Any]) -> Optional[int]:
    return cell["events"].get("level_up", 0) if "events" in cell else None


def _sum(cells: Sequence[Mapping[str, Any]], field: str, keys: Sequence[str]) -> Optional[str]:
    """``a/b`` summed over the world's seeds, or None when any cell lacks the count."""
    rows = [cell.get(field) for cell in cells]
    if not rows or any(row is None or "not_read" in row for row in rows):
        return None
    return "/".join(str(sum(row[key] for row in rows)) for key in keys)


def world_counts(cells: Sequence[Mapping[str, Any]]) -> List[str]:
    """Level-ups, inheritances accepted/rejected, and acts after death, summed over a world's seeds."""
    levels = [_level_ups(cell) for cell in cells]
    values = (
        None if not levels or None in levels else str(sum(levels)),
        _sum(cells, "inheritances", ("accepted", "rejected")),
        _sum(cells, "dead_acts", ACTS),
    )
    return [NOT_MEASURED if value is None else value for value in values]


def _not_read_reasons(cells: Sequence[Mapping[str, Any]]) -> List[str]:
    return [f"- {cell['world']} seed {cell['seed']}: {name} {NOT_MEASURED}: {cell[name]['not_read']}"
            for cell in cells for name in ("inheritances", "dead_acts") if "not_read" in cell.get(name, {})]


def report_lines(new: Sequence[Mapping[str, Any]], reference: Optional[Sequence[Mapping[str, Any]]]) -> List[str]:
    """``new`` and ``reference`` are cells; the reference is the last good batch, when there is one."""
    lines = ["### New game logic (listed, not an alarm; per world, all seeds; in brackets the reference batch)",
             "| world | level-ups | inheritances accepted/rejected | acts after death: blows/meals/loot/moves |", "|---|---|---|---|"]
    for world in sorted({cell["world"] for cell in new}):
        now = world_counts([cell for cell in new if cell["world"] == world])
        before = world_counts([cell for cell in reference if cell["world"] == world]) if reference is not None else None
        lines.append(f"| {world} | " + " | ".join(value if before is None else f"{value} ({old})" for value, old in zip(now, before or now)) + " |")
    lines.append(f"- acts in the tick of death: {NOT_MEASURED}; no record holds the order inside a tick")
    return lines + _not_read_reasons(new)
