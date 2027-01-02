"""The nightly batch keeps each cell's review record (docs/observability/review_record.md): pack it out of the run folder and say if it is whole.

The shard keeps its run folders and this runs after the harness, so a crashed or timed-out cell's record is kept too. Nothing here fails a cell:
a record that is missing, cut or unreadable, or a copy that fails, is a state that the report lists. The same read sums what each creature did
(``nightly_batch_activity``), so the report job does not have to download the records; that sum is kept only for a whole record.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional

from tools.test_architecture import nightly_batch_activity as activity

RECORD_NAME = "review_record.jsonl"
SCHEMA = 1
WHOLE, MISSING = "whole", "missing"
LIVING = Path(__file__).resolve().parents[2] / "data" / "content" / "living"


def record_name(world: str, seed: int) -> str:
    return f"{world}__s{seed}.review_record.jsonl.gz"


def status_name(world: str, seed: int) -> str:
    return f"{world}__s{seed}.review_record.json"


class _Reader:
    """The record's reader rule over its lines: a missing ``seq`` or tick is a gap; a missing footer or a cut line is a cut record."""

    def __init__(self, sum_of: Optional[activity.Activity] = None) -> None:
        self.activity = sum_of  # None once a row cannot be summed: that run then reads "not measured"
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
        self._sum(row)

    def _sum(self, row: Mapping[str, Any]) -> None:
        if self.activity is None or self.hole or self.cut:
            return
        try:
            self.activity.feed(row)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            self.activity = None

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


def explorers_of(living: Path = LIVING) -> List[str]:
    """The species whose drive profile holds a curiosity drive, read from the two data files."""
    import yaml  # noqa: PLC0415 - only the shard sums

    profiles, species = (yaml.safe_load((living / name).read_text(encoding="utf-8")) for name in ("drive_profiles.yaml", "species.yaml"))
    curious = {profile["id"] for profile in profiles if "curiosity" in profile["drives"]}
    return sorted(one["id"] for one in species if one.get("drive_profile") in curious)


def needless_of(living: Path = LIVING) -> List[str]:
    """The species whose need profile has neither hunger nor sleep (the undead and their like), read from the two data files."""
    import yaml  # noqa: PLC0415 - only the shard sums

    profiles, species = (yaml.safe_load((living / name).read_text(encoding="utf-8")) for name in ("need_profiles.yaml", "species.yaml"))
    none = {p["id"] for p in profiles if p["needs"].get("hunger", "none") == "none" and p["needs"].get("sleep", "none") == "none"}
    return sorted(one["id"] for one in species if one.get("need_profile") in none)


def _new_sum() -> Optional[activity.Activity]:
    try:
        from src.engine.service_prices import REST_PRICE_GOLD  # noqa: PLC0415 - only the shard, which has the game, sums

        bed_price: Optional[int] = REST_PRICE_GOLD
    except Exception:  # noqa: BLE001 - without the price the rest of the block is still kept
        bed_price = None
    try:
        from src.core.calendar import TICKS_PER_DAY  # noqa: PLC0415 - as the price above
        from src.core.calendar import is_night as game_is_night  # noqa: PLC0415 - as the price above

        is_night: Optional[Callable[[int], bool]] = game_is_night
        ticks_per_day: Optional[int] = TICKS_PER_DAY
    except Exception:  # noqa: BLE001 - without the calendar the rest of the block is still kept
        is_night = None
        ticks_per_day = None
    try:
        explorers: Optional[List[str]] = explorers_of()
    except Exception:  # noqa: BLE001 - without the data files the kinds are shown in one list
        explorers = None
    try:
        needless: Optional[List[str]] = needless_of()
    except Exception:  # noqa: BLE001 - without the data files the long stands have no number of their own
        needless = None
    try:
        return activity.Activity(activity.load_settings(), bed_price, is_night, explorers, ticks_per_day, needless)
    except Exception:  # noqa: BLE001 - a bad settings file must not lose the record
        return None


def _pack(source: Path, target: Path) -> Dict[str, Any]:
    reader, raw = _Reader(_new_sum()), 0
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as lines, gzip.open(target, "wb") as packed:
        for line in lines:
            packed.write(line)
            raw += len(line)
            reader.read(line)
    state = reader.state()
    if state["state"] == WHOLE and reader.activity is not None:
        state["activity"] = reader.activity.summary()
    return {**state, "bytes": raw, "packed_bytes": target.stat().st_size}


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
        status: Dict[str, Any] = json.loads((docs / status_name(world, seed)).read_text(encoding="utf-8"))
        return status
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
