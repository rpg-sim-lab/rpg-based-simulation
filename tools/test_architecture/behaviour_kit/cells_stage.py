"""The cells stage: the cell matrix (worlds x seeds on base and on head) through the one probe host, with the library-owned checks no spy can skip.

Order, strictly serial, the host gate before every command: pins against the head tree, then one ``cell_probe`` per cell (its own ``.out`` and json), then one twin cell per
world on head with ``state_hash`` only. A blind spy, a spy error, a pin mismatch, a twin whose per-tick hashes differ from the spied run, a cell json without ``schema: 1`` or
with another params sha, or a cell that ends without its summary line is a STOP naming the spy and the cell. Base-vs-head differences of a target module or a final hash are notes.
The spy files and the probe load from the kit's own tree for both sides, so base and head are measured by identical spies.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from tools.rpg_measure.behaviour_probes import spies as spy_lib
from tools.test_architecture.behaviour_kit import resume, spy_pins
from tools.test_architecture.behaviour_kit.model import (
    EXIT_HOST_BUSY,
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
        except spy_lib.SpyError as exc:
            result.stops.append(f"cells: {exc}")
            result.status = STOP
            return result
        if cfg.hash_every > cfg.ticks:
            result.stops.append(f"cells: hash_every {cfg.hash_every} is larger than ticks {cfg.ticks}, so state_hash records no hash and the twin would compare nothing")
        pin_stops, pin_notes = spy_pins.compare(cfg.pins, ctx.trees["head"], {d.name: d.path for d in decls}, {d.name: d.patch_targets for d in decls})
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
        resumed: List[str] = []
        for side in ("base", "head"):
            for world in cfg.worlds:
                for seed in cfg.seeds:
                    label = f"cells_{side}_{world}_s{seed}"
                    doc = self._cell(ctx, result, label, side, world, seed, list(cfg.spies), sha, resumed)
                    if doc is None:
                        return self._finish(result, docs, resumed, decls)
                    docs[label] = doc
                    resume.record_cell(cells_dir, label, doc)
        for world in cfg.worlds:
            seed = cfg.seeds[0]
            twin = self._cell(ctx, result, f"cells_twin_{world}_s{seed}", "head", world, seed, [], sha, resumed)
            if twin is None:
                return self._finish(result, docs, resumed, decls)
            stops = len(result.stops)
            self._compare_twin(result, world, seed, docs[f"cells_head_{world}_s{seed}"], twin)
            resume.record_twin(cells_dir, f"cells_head_{world}_s{seed}", f"cells_twin_{world}_s{seed}", len(result.stops) == stops)
        self._judge(result, docs)
        return self._finish(result, docs, resumed, decls)

    # ------------------------------------------------------------------------------------------------------------------------ one cell
    def _cell(self, ctx: Context, result: StageResult, label: str, side: str, world: str, seed: int, spies: List[str], sha: str, resumed: List[str]) -> Optional[Dict[str, Any]]:
        path = ctx.out / "cells" / f"{label}.json"
        existing = self._read(path)
        if existing is not None and existing.get("schema") == SCHEMA and existing.get("params_sha") == sha:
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
        return doc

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
                if head is not None and head.get("final_hash") != doc.get("final_hash"):
                    result.notes.append(f"final hash differs base vs head: {label.replace('cells_base_', '')}")

    @staticmethod
    def _compare_twin(result: StageResult, world: str, seed: int, spied: Dict[str, Any], twin: Dict[str, Any]) -> None:
        a = spied.get("spies", {}).get(BUILTIN, {}).get("records", {}).get("hashes", [])
        b = twin.get("spies", {}).get(BUILTIN, {}).get("records", {}).get("hashes", [])
        if not a or not b:
            result.stops.append(f"cells: twin of {world} s{seed}: no state hash was recorded ({len(a)} spied, {len(b)} twin), so the twin compared nothing")
            return
        for (ta, ha), (tb, hb) in zip(a, b):
            if ta != tb or ha != hb:
                result.stops.append(f"cells: twin of {world} s{seed}: the spied run and the state_hash-only run first differ at tick {ta}")
                return
        if len(a) != len(b):
            result.stops.append(f"cells: twin of {world} s{seed}: {len(a)} hashes spied, {len(b)} in the twin")
        elif spied.get("final_hash") != twin.get("final_hash"):
            result.stops.append(f"cells: twin of {world} s{seed}: the final hashes differ")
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

    def _finish(self, result: StageResult, docs: Dict[str, Dict[str, Any]], resumed: List[str], decls: List[Any]) -> StageResult:
        for d in decls:
            summary = spy_lib.load_summary(d.name, self.spy_dir)
            cells = {label: doc["spies"][d.name]["records"] for label, doc in sorted(docs.items()) if d.name in doc.get("spies", {})}
            if summary is not None and cells:
                result.notes += [f"{d.name}: {line}" for line in summary(cells)]
        if resumed:
            result.notes.append("resumed cells (same job dir, same params sha): " + ", ".join(resumed))
        result.notes.append(f"cells: {len(docs)} cells, {len(result.stops)} stops")
        result.status = STOP if result.stops else PASS
        return result
