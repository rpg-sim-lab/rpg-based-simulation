"""The nightly batch keeps each cell's review record (docs/observability/review_record.md): pack it out of the run folder and say if it is whole.

The shard keeps its run folders and this runs after the harness, so a crashed or timed-out cell's record is kept too. Nothing here fails a cell:
a record that is missing, cut or unreadable, or a copy that fails, is a state that the report lists.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

RECORD_NAME = "review_record.jsonl"
SCHEMA = 1
WHOLE, MISSING = "whole", "missing"


def record_name(world: str, seed: int) -> str:
    return f"{world}__s{seed}.review_record.jsonl.gz"


def status_name(world: str, seed: int) -> str:
    return f"{world}__s{seed}.review_record.json"


class _Reader:
    """The record's reader rule over its lines: a missing ``seq`` or tick is a gap; a missing footer or a cut line is a cut record."""

    def __init__(self) -> None:
        self.rows = 0
        self.tick: Optional[int] = None
        self.hole: Optional[str] = None
        self.footer: Optional[Mapping[str, Any]] = None
        self.cut = False

    def read(self, line: bytes) -> None:
        try:
            row = json.loads(line)
            kind, seq, tick = row["type"], row["seq"], row["t"]
        except (ValueError, KeyError, TypeError):
            self.cut = True
            return
        if self.rows == 0 and (kind != "header" or row.get("schema") != SCHEMA):
            self.hole = f"the first row is not a header of schema {SCHEMA}"
        if seq != self.rows and self.hole is None:
            self.hole = f"seq {self.rows} is missing"
        if kind in ("tick", "key"):
            if self.tick is not None and tick > self.tick + 1 and self.hole is None:
                self.hole = f"tick {self.tick + 1} is missing"
            self.tick = tick
        if kind == "footer":
            self.footer = row
        self.rows = seq + 1

    def state(self) -> Dict[str, Any]:
        footer = self.footer or {}
        if footer.get("reason") == "size_cap":
            return {"state": "size_cap", "detail": f"ends at tick {footer.get('t')}"}
        lost = [name for name in ("dropped", "write_failures", "flush_failures") if footer.get(name)]
        hole = self.hole or (f"the footer counts {', '.join(lost)}" if lost else None)
        if hole:
            return {"state": "gap", "detail": hole}
        if self.cut or self.footer is None:
            return {"state": "cut", "detail": f"no footer; ends at tick {self.tick}"}
        return {"state": WHOLE}


def _pack(source: Path, target: Path) -> Dict[str, Any]:
    reader, raw = _Reader(), 0
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as lines, gzip.open(target, "wb") as packed:
        for line in lines:
            packed.write(line)
            raw += len(line)
            reader.read(line)
    return {**reader.state(), "bytes": raw, "packed_bytes": target.stat().st_size}


def _source_of(runs: Path, world: str, seed: int) -> Optional[Path]:
    """The record of the harness's run of this cell (run id ``rpg-gate-<world>-s<seed>-<sha>-<token>``); the newest when there are several."""
    found = sorted(runs.glob(f"rpg-gate-{world}-s{seed}-*/{RECORD_NAME}"), key=lambda path: path.stat().st_mtime)
    return found[-1] if found else None


def keep(runs: Path, world: str, seeds: Iterable[int], out: Path, docs: Path) -> None:
    """Pack each seed's record into ``out`` and write its state beside the cell's document in ``docs``."""
    docs.mkdir(parents=True, exist_ok=True)
    for seed in seeds:
        try:
            source = _source_of(runs, world, seed)
            status = {"state": MISSING} if source is None else _pack(source, out / record_name(world, seed))
        except OSError as exc:
            status = {"state": "copy_failed", "detail": f"{type(exc).__name__}: {exc}"}
        (docs / status_name(world, seed)).write_text(json.dumps(status, sort_keys=True), encoding="utf-8")


def status_of(docs: Path, world: str, seed: int) -> Dict[str, Any]:
    try:
        return json.loads((docs / status_name(world, seed)).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"state": MISSING}


def report_lines(cells: List[Mapping[str, Any]]) -> List[str]:
    """Per world: how many seeds have a whole record, and each one that does not. Listed only, never an alarm."""
    lines = ["### Review records (listed, not an alarm; kept 14 days)"]
    for world in sorted({cell["world"] for cell in cells}):
        mine = [(cell["seed"], cell.get("review_record") or {"state": MISSING}) for cell in cells if cell["world"] == world]
        whole = sum(1 for _, record in mine if record["state"] == WHOLE)
        other = [f"seed {seed} {record['state']}" + (f" ({record['detail']})" if record.get("detail") else "") for seed, record in mine if record["state"] != WHOLE]
        lines.append(f"- {world}: whole for {whole} of {len(mine)} seeds" + (f"; {', '.join(other)}" if other else ""))
    packed = sum((cell.get("review_record") or {}).get("packed_bytes", 0) for cell in cells)
    return lines + [f"- all packed records together: {packed / 1e6:.1f} MB"]
