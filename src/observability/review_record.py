"""
src/observability/review_record.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE

The review record: one JSON-lines file per run saying where every body is on every tick, with full key rows, changed-fields tick rows and typed marks
(docs/observability/review_record.md). A read-only observer on the cause record's per-tick hook, so it runs in every governor mode and every
observability mode; on only when ``OBS_REVIEW_RECORD`` is set. No simulation state is written; rows are serialised and written off the tick path.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import yaml

from src.content.blow_settings import full_readiness
from src.core.state import AuthoritativeState
from src.observability.config import ObservabilityConfig
from src.observability.review_record_rows import (
    FIELDS_BY_NAME,
    arrival_how,
    body_facts,
    body_fields,
    mode_name,
    people_names,
    static_world,
)
from src.observability.row_file import RowFile, open_next_free
from src.observability.tick_facts import (
    attacks,
    blows_of,
    death_fact,
    removal_fact,
    struck_with,
)

logger = logging.getLogger(__name__)

SCHEMA = 1
SETTINGS_FILE = Path(__file__).resolve().parents[2] / "config" / "simulation_quality" / "review_record.yaml"
FILE_STEM = "review_record"
QUEUE_SIZE = 100_000
BYTES_PER_MB = 1024 * 1024
SHUTDOWN = "shutdown"
SIZE_CAP = "size_cap"

Written = Dict[str, Tuple[Any, int]]  # per field of a body: the value last written and the tick it was written on


@dataclass(frozen=True, slots=True)
class ReviewSettings:
    """The key interval, the size cap and the step of a need, read from config/simulation_quality/review_record.yaml."""

    keyframe_every_ticks: int
    size_cap_mb: int
    need_step: int


def load_review_settings(path: Optional[os.PathLike] = None) -> ReviewSettings:
    """The record's settings. Raises on a missing or invalid file: an explicitly requested record must not start half set up."""
    target = Path(path) if path is not None else SETTINGS_FILE
    with open(target, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"{target}: expected a mapping with keyframe_every_ticks, size_cap_mb and need_step")
    values = {}
    for name in ("keyframe_every_ticks", "size_cap_mb", "need_step"):
        value = raw.get(name)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{target}: {name} must be a positive integer, got {value!r}")
        values[name] = value
    return ReviewSettings(**values)


class ReviewRecord:
    """One run's observer. ``observe`` once per tick, ``close`` once."""

    def __init__(self, run_dir: str, run_id: str, settings: ReviewSettings) -> None:
        self.run_id = run_id
        self.settings = settings
        self._seq = 0
        self._started = False
        self._closed = False
        self._last_tick: Optional[int] = None
        self._followed: Dict[int, Written] = {}  # last written fields of every body still followed: alive at the last row
        self._seen: Set[int] = set()  # bodies with a body row
        self._ended: Set[int] = set()  # bodies with a death or gone mark
        self._mode: Optional[str] = None
        self._force_key = False
        self._errors = 0
        self._keys_forced = 0
        self._lost_seen = 0  # the file's failed writes and flushes at the last tick
        self.file = RowFile(lambda: open_next_free(run_dir, FILE_STEM), QUEUE_SIZE, "review record", flush_each_drain=True,
                            byte_cap=settings.size_cap_mb * BYTES_PER_MB)

    @classmethod
    def open_for(cls, run_id: str, run_dir: Optional[str]) -> Optional["ReviewRecord"]:
        """The record for this run, or None when it is switched off. Raises when it is on and cannot start (settings, no run folder)."""
        if not ObservabilityConfig.review_record_enabled():
            return None
        settings = load_review_settings()
        if not run_dir:
            raise ValueError("review record: switched on but the run has no folder to write into")
        return cls(run_dir, run_id, settings)

    def observe(self, prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> None:
        """Record one tick. Never raises into the tick: an error is counted, leaves a hole, and the next tick writes a key."""
        if self._closed:
            return
        if self.file.stopped:
            self.close(SIZE_CAP)
            return
        self._last_tick = current.tick
        lost = self.file.lost_rows_possible()
        if lost != self._lost_seen:  # rows may be missing from the file: the next row is a key a reader can restart from
            self._lost_seen = lost
            self._force_key = True
        try:
            rows = self._tick_rows(prior, current, update)
        except Exception:
            if not self._errors:
                logger.exception("review record: observe failed; the tick is unaffected, the footer counts it and the next row is a key")
            self._errors += 1
            self._seq += 1
            self._force_key = True
            return
        self._send(rows)

    def close(self, reason: str = SHUTDOWN) -> None:
        """Write the footer and close the file; at the size cap the rows still queued count as dropped. Never raises into the run's shutdown."""
        if self._closed:
            return
        self._closed = True
        try:
            footer: Dict[str, Any] = {"type": "footer", "t": self._last_tick, "seq": self._seq, "errors": self._errors, "keys_forced": self._keys_forced,
                                      "reason": reason}
            self.file.close(footer, discard_queued=reason == SIZE_CAP)
        except Exception:
            logger.exception("review record: closing failed; the file may have no footer")

    def _send(self, rows: List[Dict[str, Any]]) -> None:
        for row in rows:
            row["seq"] = self._seq
            self._seq += 1
            if not self.file.push(row):
                self._force_key = True
                if row["type"] == "body":
                    self._seen.discard(row["id"])  # sent again on the next tick, so the body keeps its kind

    def _tick_rows(self, prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> List[Dict[str, Any]]:
        """The rows of one tick. The observer's own memory changes only once every row is built, so a raise leaves it as it was."""
        rows: List[Dict[str, Any]] = []
        followed, seen, mode = self._followed, set(self._seen), self._mode
        if not self._started:
            rows, followed, mode = self._start_rows(prior, current.seed)
            seen = set(prior.entities)
        tick = current.tick
        rows.extend({"type": "body", "t": tick, **body_facts(entity)} for eid, entity in sorted(current.entities.items()) if eid not in seen)
        seen.update(current.entities)
        deaths, dead = _death_marks(prior, current, self._ended)
        gone, removed = _gone_marks(prior, current, self._ended | dead)
        rows.extend(_arrival_marks(prior, current, update) + deaths + gone + _fight_marks(prior, current, update))
        now = {eid: body_fields(e, self.settings, prior.entities.get(eid)) for eid, e in sorted(current.entities.items())
               if e.combat.alive or eid in followed}
        now_mode = mode_name(current)
        forced = self._force_key
        if forced or tick % self.settings.keyframe_every_ticks == 0:
            row, written = _key_row(tick, now, now_mode)
        else:
            row, written = _tick_row(tick, now, followed, now_mode if now_mode != mode else None)
        rows.append(row)
        self._started = True
        self._followed = {eid: w for eid, w in written.items() if now[eid]["alive"]}  # a body that died is written on its death tick, then no more
        self._seen, self._mode = seen, now_mode
        self._ended = self._ended | dead | removed
        self._force_key = False
        self._keys_forced += forced
        return rows

    def _start_rows(self, prior: AuthoritativeState, seed: int) -> Tuple[List[Dict[str, Any]], Dict[int, Written], str]:
        """The header, a body row for every body there at the start, and the first key, from the state before the first tick."""
        first = {eid: body_fields(e, self.settings) for eid, e in sorted(prior.entities.items()) if e.combat.alive}
        mode = mode_name(prior)
        rows: List[Dict[str, Any]] = [{"type": "header", "t": prior.tick, "schema": SCHEMA, "run_id": self.run_id, "seed": seed,
                                       "keyframe_every": self.settings.keyframe_every_ticks, "full_readiness": full_readiness(),
                                       "world": static_world(prior), "peoples": people_names()}]
        rows.extend({"type": "body", "t": prior.tick, **body_facts(entity)} for _, entity in sorted(prior.entities.items()))
        row, written = _key_row(prior.tick, first, mode)
        rows.append(row)
        return rows, written, mode


def _written(fields: Dict[str, Any], tick: int) -> Written:
    return {name: (value, tick) for name, value in fields.items()}


def _key_row(tick: int, now: Dict[int, Dict[str, Any]], mode: str) -> Tuple[Dict[str, Any], Dict[int, Written]]:
    """Every field of every body, and that as what is now the last written."""
    row = {"type": "key", "t": tick, "mode": mode, "bodies": {str(eid): f for eid, f in now.items()}}
    return row, {eid: _written(f, tick) for eid, f in now.items()}


def _tick_row(tick: int, now: Dict[int, Dict[str, Any]], followed: Dict[int, Written],
              changed_mode: Optional[str]) -> Tuple[Dict[str, Any], Dict[int, Written]]:
    """Per body only the fields whose entry says they changed since they were last written (all of them for a body not followed yet); the mode only when
    it changed. With the row, what is now the last written."""
    changed, written = {}, {}
    for eid, fields in now.items():
        last = followed.get(eid, {})
        diff = {name: value for name, value in fields.items()
                if name not in last or FIELDS_BY_NAME[name].changed(last[name][0], value, tick - last[name][1])}
        written[eid] = {**last, **_written(diff, tick)}
        if diff:
            changed[str(eid)] = diff
    row: Dict[str, Any] = {"type": "tick", "t": tick, "bodies": changed}
    if changed_mode is not None:
        row["mode"] = changed_mode
    return row, written


def _arrival_marks(prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> List[Dict[str, Any]]:
    """A body not in the state before the tick, with the source the update declares for it."""
    sources = getattr(update, "entity_spawn_sources", None) or {}
    return [{"type": "mark", "kind": "arrival", "t": current.tick, "body": eid, "how": arrival_how(sources.get(eid))}
            for eid in sorted(current.entities) if eid not in prior.entities]


def _death_marks(prior: AuthoritativeState, current: AuthoritativeState, ended: Set[int]) -> Tuple[List[Dict[str, Any]], Set[int]]:
    """A body whose death record appears this tick and that has no mark yet; with the ids marked."""
    facts = [f for f in (death_fact(prior, current, eid) for eid in sorted(current.entities) if eid not in ended) if f is not None]
    marks = [{"type": "mark", "kind": "death", "t": current.tick, "body": f.body_id, "cause": f.cause, "hazard_kind": f.hazard_kind,
              "last_attacker": f.last_attacker_id, "killer": None if f.killer is None else f.killer["eid"]} for f in facts]
    return marks, {f.body_id for f in facts}


def _gone_marks(prior: AuthoritativeState, current: AuthoritativeState, ended: Set[int]) -> Tuple[List[Dict[str, Any]], Set[int]]:
    """A body alive before the tick, absent after it, with no death record and no mark yet; with the ids marked."""
    alive_before = [eid for eid, before in sorted(prior.entities.items()) if before.combat.alive and eid not in ended]
    facts = [f for f in (removal_fact(prior, current, eid) for eid in alive_before) if f is not None]
    marks = [{"type": "mark", "kind": "gone", "t": current.tick, "body": f.body_id, "last_attacker": f.last_attacker_id} for f in facts]
    return marks, {f.body_id for f in facts}


def _fight_marks(prior: AuthoritativeState, current: AuthoritativeState, update: Any) -> List[Dict[str, Any]]:
    """Every entity-on-entity combat hit of the tick, as the gate's attack rows count them, with what the attacker struck that victim with (``struck_with``);
    ``grazed`` counts the blows of those that only grazed, left out when none."""
    marks = []
    for attacker, victim, outcome, damage in attacks(prior, current, update):
        mark = {"type": "mark", "kind": "fight", "t": current.tick, "attacker": attacker.id, "victim": victim.id, "outcome": outcome, "damage": damage}
        blows = blows_of(update, attacker.id, victim.id)
        mark.update(struck_with(blows))
        grazes = sum(b.grazed for b in blows)
        if grazes:
            mark["grazed"] = grazes
        marks.append(mark)
    return marks
