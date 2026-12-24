"""The cells stage: the cell matrix (worlds x seeds on base and on head) through the one probe host, with the library-owned checks no spy can skip.

Order, strictly serial, the host gate before every command: pins against the head tree, then one ``cell_probe`` per cell (its own ``.out`` and json), then one twin cell per
world on head with ``state_hash`` only
(every head cell with ``twin_all``). A blind spy, a spy error, a pin mismatch, a twin whose per-tick hashes differ from the spied run, a cell json without ``schema: 1`` or
with another params sha, or a cell that ends without its summary line is a STOP naming the spy and the cell. So is a summary that raises, and a cell with no readable cause record when the
job asked for one. Base-vs-head differences of a target module or a final hash are notes; each base and head pair also gets its first differing hashed tick. A spy's
summary may add findings and stops; summaries run only on a complete base and head matrix.
The spy files and the probe load from the kit's own tree for both sides, so base and head are measured by identical spies.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from tools.rpg_measure.behaviour_probes import spies as spy_lib
from tools.test_architecture.behaviour_kit import death_table, resume, spy_pins
from tools.test_architecture.behaviour_kit.model import (
    EXIT_HOST_BUSY,
    FINDINGS,
    PASS,
    STOP,
    StageResult,
)
from tools.test_architecture.behaviour_kit.runner import Command, clean_env, run_command
from tools.test_architecture.behaviour_kit.static_stage import Context

KIT_ROOT = Path(__file__).resolve().parents[3]
PROBE = KIT_ROOT / "tools" / "rpg_measure" / "behaviour_probes" / "cell_probe.py"
CELL_SUMMARY = re.compile(r"^cell_probe: ok ")
SCHEMA = 1
TWIN_CAUSES = " (the cause is the spies, the cause record, which the twin runs without, or the simulation itself not repeating)"
BUILTIN = spy_lib.BUILTIN


def params_sha(ctx: Context, spies: List[str]) -> str:
    """The one value a cell json is resumed against: the config bytes, the spies, the hash cadence and the two shas under test."""
    cfg = ctx.config
    doc = {"config": cfg.sha256, "spies": spies, "hash_every": cfg.hash_every, "base": ctx.base, "head": ctx.head}
    return hashlib.sha256(json.dumps(doc, sort_keys=True).encode("utf-8")).hexdigest()


class CellsStage:
    name = "cells"

    def __init__(self, spy_dir: Path = spy_lib.HERE) -> None:
        self.spy_dir = spy_dir  # tests point this at a directory of fake spies

    def run(self, ctx: Context) -> StageResult:
        result = StageResult(self.name)
        cfg = ctx.config
        try:
            decls = [spy_lib.load(n, self.spy_dir) for n in (BUILTIN, *cfg.spies)]
            summaries = {d.name: fn for d in decls for fn in [spy_lib.load_summary(d.name, self.spy_dir)] if fn is not None}  # before any cell, not after hours of runs
        except Exception as exc:  # noqa: BLE001 - a spy or summary file that does not load is a STOP naming it
            result.stops.append(f"cells: {type(exc).__name__}: {exc}")
            result.status = STOP
            return result
        if cfg.hash_every > cfg.ticks:
            result.stops.append(f"cells: hash_every {cfg.hash_every} is larger than ticks {cfg.ticks}, so state_hash records no hash and the twin would compare nothing")
        result.stops += [f"cells: spy {d.name} needs the cause record and cells.cause_record is off" for d in decls if d.needs_cause_record and not cfg.cause_record]
        pin_stops, pin_notes = spy_pins.compare(cfg.pins, ctx.trees["head"], {d.name: d.path for d in decls}, {d.name: d.patch_targets for d in decls}, {d.name: spy_lib.pinned_extras(d) for d in decls})
        result.stops += pin_stops
        result.notes += pin_notes
        if result.stops:
            result.status = STOP
            return result
        for d in decls:
            if d.patch_targets:
                self._target_notes(ctx, result, d)
        sha = params_sha(ctx, list(cfg.spies))
        cells_dir = ctx.out / "cells"
        cells_dir.mkdir(parents=True, exist_ok=True)
        docs: Dict[str, Dict[str, Any]] = {}
        required = any(d.needs_cause_record for d in decls)
        resumed: List[str] = []
        if cfg.twin_all or cfg.cause_record or not cfg.recording:
            result.notes.append(f"settings: recording {'on' if cfg.recording else 'off'}, cause_record {'on' if cfg.cause_record else 'off'}, twin_all {'on' if cfg.twin_all else 'off'}")
        for side in ("base", "head"):
            for world in cfg.worlds:
                for seed in cfg.seeds:
                    label = f"cells_{side}_{world}_s{seed}"
                    doc = self._cell(ctx, result, label, side, world, seed, list(cfg.spies), sha, resumed, record=cfg.cause_record, required=required)
                    if doc is None:
                        return self._finish(ctx, result, docs, resumed, summaries)
                    docs[label] = doc
                    resume.record_cell(cells_dir, label, doc)
        for world in cfg.worlds:
            for seed in cfg.seeds if cfg.twin_all else cfg.seeds[:1]:
                twin = self._cell(ctx, result, f"cells_twin_{world}_s{seed}", "head", world, seed, [], sha, resumed, record=False, required=False)
                if twin is None:
                    return self._finish(ctx, result, docs, resumed, summaries)
                stops = len(result.stops)
                self._compare_twin(result, world, seed, docs[f"cells_head_{world}_s{seed}"], twin)
                resume.record_twin(cells_dir, f"cells_head_{world}_s{seed}", f"cells_twin_{world}_s{seed}", len(result.stops) == stops)
        self._judge(result, docs)
        return self._finish(ctx, result, docs, resumed, summaries)

    # ------------------------------------------------------------------------------------------------------------------------ one cell
    def _cell(self, ctx: Context, result: StageResult, label: str, side: str, world: str, seed: int, spies: List[str], sha: str, resumed: List[str], *, record: bool, required: bool) -> Optional[Dict[str, Any]]:
        path = ctx.out / "cells" / f"{label}.json"
        existing = self._read(path)
        if existing is not None and existing.get("schema") == SCHEMA and existing.get("params_sha") == sha and self._reusable(existing, record, required):
            resumed.append(label)
            return existing
        if ctx.gate() == EXIT_HOST_BUSY:
            result.host_busy = True
            result.stops.append(f"cells: the host became busy (busy_gate rc 9) before {label}; nothing further ran")
            return None
        tree = ctx.trees[side]
        argv = [ctx.python, "-B", str(PROBE), world, str(seed), str(ctx.config.ticks), str(path), "--hash-every", str(ctx.config.hash_every), "--params-sha", sha]
        if spies:
            argv += ["--spies", ",".join(spies)]
        if not ctx.config.recording:
            argv += ["--recording", "off"]
        if record:
            argv += ["--cause-record", str(self._fresh_dir(ctx.out / "cause_record", label))]
        tmp = ctx.out / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        env = {**clean_env(ctx.python, tmp), "PYTHONHASHSEED": "0", "PYTHONPATH": str(tree)}
        res = run_command(Command(label, argv, tree, env, CELL_SUMMARY), ctx.out, ctx.process)
        result.commands.append(res)
        if not res.passed:
            result.stops.append(f"cells: {label}: {res.reason}")
            return None
        doc = self._read(path)
        if doc is None:
            result.stops.append(f"cells: {label}: the probe ended ok but wrote no readable json")
            return None
        if doc.get("schema") != SCHEMA or doc.get("params_sha") != sha:
            result.stops.append(f"cells: {label}: the cell json has schema {doc.get('schema')!r} and params sha {str(doc.get('params_sha'))[:12]!r}, not schema {SCHEMA} and {sha[:12]}")
            return None
        if record:  # without a spy that needs it, a missing or refused record stays in the json and the run goes on
            error = "the cell json says nothing about the cause record" if "cause_record" not in doc else self._record_error(doc) if required else ""
            if error:
                result.stops.append(f"cells: {label}: no usable cause record on the {side} side: {error}")
                return None
        return doc

    @classmethod
    def _reusable(cls, doc: Dict[str, Any], record: bool, required: bool) -> bool:
        """With the record on, a json with neither a death tally nor a record error is older than the death table and is run again."""
        if not record:
            return True
        if cls._record_error(doc):
            return not required
        return "deaths" in (doc.get("cause_record") or {})

    @staticmethod
    def _record_error(doc: Dict[str, Any]) -> str:
        return str((doc.get("cause_record") or {}).get("error", ""))

    @staticmethod
    def _fresh_dir(root: Path, label: str) -> Path:
        """A directory no earlier run of this cell wrote into (nothing is deleted)."""
        root.mkdir(parents=True, exist_ok=True)
        n = 0
        while True:
            path = root / (f"{label}.{n}" if n else label)
            try:
                path.mkdir()
                return path
            except FileExistsError:
                n += 1

    @staticmethod
    def _read(path: Path) -> Optional[Dict[str, Any]]:
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return doc if isinstance(doc, dict) else None

    # --------------------------------------------------------------------------------------------------------------------------- checks
    @staticmethod
    def _judge(result: StageResult, docs: Dict[str, Dict[str, Any]]) -> None:
        for label, doc in sorted(docs.items()):
            pool = " (target may run in worker processes)" if doc.get("pool_kind") == "process" else ""
            for b in doc.get("blind", []):
                result.stops.append(f"cells: blind spy {b['spy']} on {label}: {b['reason']}{pool}")
            for e in doc.get("exempt", []):
                result.notes.append(f"silent spy {e['spy']} on {label} is exempt: {e['exempt']} ({e['reason']})")
            for name, rec in sorted(doc.get("spies", {}).items()):
                if rec.get("errors"):
                    result.stops.append(f"cells: spy {name} raised {rec['errors']} time(s) on {label}: {'; '.join(rec.get('error_texts', []))}")
            result.notes.append(f"{label}: executor {doc.get('executor')} pool {doc.get('pool_kind')} runner {doc.get('runner')} final_hash {doc.get('final_hash')}")
        for label, doc in sorted(docs.items()):
            if label.startswith("cells_base_"):
                head = docs.get(label.replace("cells_base_", "cells_head_", 1))
                if head is None:
                    continue
                cell = label.replace("cells_base_", "")
                if head.get("final_hash") != doc.get("final_hash"):
                    result.notes.append(f"final hash differs base vs head: {cell}")
                result.notes.append(f"first tick where base and head state hashes differ: {first_diff(doc, head)} ({cell}, hashed every {doc.get('hash_every')} ticks)")

    @staticmethod
    def _compare_twin(result: StageResult, world: str, seed: int, spied: Dict[str, Any], twin: Dict[str, Any]) -> None:
        a = spied.get("spies", {}).get(BUILTIN, {}).get("records", {}).get("hashes", [])
        b = twin.get("spies", {}).get(BUILTIN, {}).get("records", {}).get("hashes", [])
        if not a or not b:
            result.stops.append(f"cells: twin of {world} s{seed}: no state hash was recorded ({len(a)} spied, {len(b)} twin), so the twin compared nothing")
            return
        for (ta, ha), (tb, hb) in zip(a, b):
            if ta != tb or ha != hb:
                result.stops.append(f"cells: twin of {world} s{seed}: the spied run and the state_hash-only run first differ at tick {ta}" + TWIN_CAUSES)
                return
        if len(a) != len(b):
            result.stops.append(f"cells: twin of {world} s{seed}: {len(a)} hashes spied, {len(b)} in the twin" + TWIN_CAUSES)
        elif spied.get("final_hash") != twin.get("final_hash"):
            result.stops.append(f"cells: twin of {world} s{seed}: the final hashes differ" + TWIN_CAUSES)
        else:
            result.notes.append(f"twin of {world} s{seed}: {len(b)} hashes and the final hash equal the spied run")

    @staticmethod
    def _target_notes(ctx: Context, result: StageResult, decl: Any) -> None:
        for target in decl.patch_targets:
            shas: Dict[str, str] = {}
            for side in ("base", "head"):
                try:
                    shas[side] = spy_pins.sha256_file(spy_pins.resolve_target(ctx.trees[side], target))
                except LookupError:
                    shas[side] = "absent"
            if shas["base"] != shas["head"]:
                result.notes.append(f"target module of {decl.name} {target} differs base vs head ({shas['base'][:12]} / {shas['head'][:12]}); expected in a behaviour PR")

    def _finish(self, ctx: Context, result: StageResult, docs: Dict[str, Dict[str, Any]], resumed: List[str], summaries: Dict[str, Any]) -> StageResult:
        cfg = ctx.config
        expected = {f"cells_{side}_{world}_s{seed}" for side in ("base", "head") for world in cfg.worlds for seed in cfg.seeds}
        if expected <= set(docs):
            for name, summarise in summaries.items():
                self._summarise(result, docs, name, summarise)
        else:
            result.notes.append(f"tables skipped: the base and head matrix is incomplete ({len(expected & set(docs))} of {len(expected)} cells)")
        lines, stops = death_table.build(docs, cfg.worlds, cfg.seeds, cfg.cause_record)
        result.tables += lines
        result.stops += stops
        if resumed:
            result.notes.append("resumed cells (same job dir, same params sha): " + ", ".join(resumed))
        found = f", {len(result.findings)} findings" if result.findings else ""
        result.notes.append(f"cells: {len(docs)} cells, {len(result.stops)} stops{found}")
        result.status = STOP if result.stops else FINDINGS if result.findings else PASS
        return result

    @staticmethod
    def _summarise(result: StageResult, docs: Dict[str, Dict[str, Any]], name: str, summarise: Any) -> None:
        cells = {label: doc["spies"][name]["records"] for label, doc in sorted(docs.items()) if name in doc.get("spies", {})}
        for label, records in cells.items():  # a head cell's records also say where its state hashes first leave base's
            base = docs.get(label.replace("cells_head_", "cells_base_", 1))
            if label.startswith("cells_head_") and base is not None and isinstance(records, dict):
                cells[label] = {**records, "first_diff": first_diff(base, docs[label])}
        if not cells:
            return
        try:
            out = spy_lib.summary_result(name, summarise(cells))
        except Exception as exc:  # noqa: BLE001 - a summary that fails is never a pass
            result.stops.append(f"cells: summary of spy {name} raised {type(exc).__name__}: {exc}")
            return
        result.notes += [f"{name}: {line}" for line in out.notes]
        result.findings += [f"{name}: {line}" for line in out.findings]
        result.stops += [f"cells: {name}: {line}" for line in out.stops]


def first_diff(base: Dict[str, Any], head: Dict[str, Any]) -> Optional[int]:
    """The first hashed tick at which the two cells' state hashes differ, or None. A tick only one side hashed counts as a difference."""
    a, b = (dict(doc.get("spies", {}).get(BUILTIN, {}).get("records", {}).get("hashes", [])) for doc in (base, head))
    return next((tick for tick in sorted(set(a) | set(b)) if a.get(tick) != b.get(tick)), None)
