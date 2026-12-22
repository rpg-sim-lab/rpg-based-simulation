"""One behaviour-kit cell: build the pinned kernel, run it with spy plugins, write ONE json and exit 0.

``python cell_probe.py <world> <seed> <ticks> <out.json> [--spies a,b] [--hash-every N] [--params-sha S]``. It is run from the kit's own tree with the ARM'S tree as
the working directory and on PYTHONPATH; it loads the spy library by file path from its own directory, so base and head are measured by identical spies. Only the
patch targets resolve inside each arm tree. ``state_hash`` is always on. A blind spy is recorded in ``blind``, never dropped; a spy exception is counted in
``errors`` with its first texts, never swallowed. Exit 0 means a json was written, not that the cell is clean; the cells stage judges the json.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

HERE = Path(__file__).resolve().parent
SCHEMA = 1
MAX_ERROR_TEXTS = 5
BUILTIN = "state_hash"


def _library():
    spec = importlib.util.spec_from_file_location("_kit_spy_library", HERE / "spies" / "__init__.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["_kit_spy_library"] = module
    spec.loader.exec_module(module)
    return module


def resolve_callable(dotted: str):
    """``(owner, attr)`` for ``pkg.mod.func`` or ``pkg.mod.Class.method``; raises LookupError when it does not resolve."""
    parts = dotted.split(".")
    for cut in range(len(parts) - 1, 0, -1):
        try:
            obj: Any = importlib.import_module(".".join(parts[:cut]))
        except ImportError:
            continue
        for name in parts[cut:-1]:
            obj = getattr(obj, name, None)
            if obj is None:
                raise LookupError(f"{dotted}: {name} not found")
        if not hasattr(obj, parts[-1]):
            raise LookupError(f"{dotted}: {parts[-1]} not found")
        return obj, parts[-1]
    raise LookupError(f"{dotted}: no importable module")


class _SpyState:
    def __init__(self, decl, hooks):
        self.decl, self.hooks = decl, hooks
        self.calls = {t: 0 for t in decl.patch_targets}
        self.errors = 0
        self.error_texts: List[str] = []
        self.unresolved: List[str] = []

    def guard(self, label: str, fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - counted, reported, never a pass
            self.errors += 1
            if len(self.error_texts) < MAX_ERROR_TEXTS:
                self.error_texts.append(f"{label}: {type(exc).__name__}: {exc}")
            return None


def _patch(states: List[_SpyState], ctx, resolve=resolve_callable) -> List[Callable[[], None]]:
    undo: List[Callable[[], None]] = []
    for st in states:
        for target in st.decl.patch_targets:
            try:
                owner, attr = resolve(target)
            except LookupError as exc:
                st.unresolved.append(str(exc))
                continue
            original = getattr(owner, attr)

            def make(st=st, target=target, original=original):
                def wrapper(*args, **kwargs):
                    result = original(*args, **kwargs)
                    st.calls[target] += 1
                    st.guard(f"on_call {target}", lambda: st.hooks.on_call(ctx, target, args, kwargs, result))
                    return result
                return wrapper

            setattr(owner, attr, make())
            undo.append(lambda owner=owner, attr=attr, original=original: setattr(owner, attr, original))
    return undo


def executor_facts(kernel) -> Dict[str, str]:
    ex = getattr(kernel, "_executor", None)
    name = f"{type(ex).__module__}.{type(ex).__qualname__}" if ex is not None else "none"
    pool = getattr(ex, "_pool", None) or getattr(ex, "pool", None)
    pool_name = type(pool).__name__ if pool is not None else ""
    return {"executor": name, "pool_kind": "process" if "Process" in name or "Process" in pool_name else "thread" if "Thread" in name or "Thread" in pool_name else "none"}


def run_cell(kernel, decls: Sequence[Any], world: str, seed: int, ticks: int, hasher: Callable[[Any], str], hash_every: int = 1, run_dir: Optional[Path] = None, resolve=resolve_callable) -> Dict[str, Any]:
    """Drive an already pinned kernel; returns the cell record (no file is written here)."""
    ctx = type("Ctx", (), {})()
    ctx.kernel, ctx.run_dir, ctx.world, ctx.seed, ctx.ticks, ctx.hasher = kernel, run_dir, world, seed, ticks, hasher
    states = []
    for decl in decls:
        hooks = decl.make_hooks()
        if hasattr(hooks, "every"):
            hooks.every = hash_every
        states.append(_SpyState(decl, hooks))
    undo = _patch(states, ctx, resolve)
    try:
        for tick in range(1, ticks + 1):
            kernel.tick_once()
            for st in states:
                st.guard(f"on_tick {tick}", lambda st=st, tick=tick: st.hooks.on_tick(ctx, tick))
        for st in states:
            if st.decl.kind == "reader":
                st.rows = st.guard("on_end", lambda st=st: st.hooks.on_end(ctx))
        final_hash = hasher(kernel.state)
        bodies = len(getattr(kernel.state, "entities", {}) or {})
    finally:
        for fn in reversed(undo):
            fn()
    spies: Dict[str, Any] = {}
    blind: List[Dict[str, str]] = []
    exempt: List[Dict[str, str]] = []
    for st in states:
        d = st.decl
        records = st.guard("records", st.hooks.records) or {}
        spies[d.name] = {"records": records, "calls": dict(st.calls), "errors": st.errors, "error_texts": st.error_texts}
        why: List[str] = [f"target did not resolve or was not patched: {u}" for u in st.unresolved]
        if d.kind == "patch" and sum(st.calls.values()) < d.min_calls:
            why.append(f"{sum(st.calls.values())} calls, fewer than min_calls {d.min_calls}")
        if d.kind == "reader" and bodies and not (getattr(st, "rows", None) or records):
            why.append("returned no rows on a cell with bodies")
        is_exempt = bool(d.exempt_worlds.get(world)) and not st.unresolved
        for reason in why:
            if is_exempt:
                exempt.append({"spy": d.name, "reason": reason, "exempt": d.exempt_worlds[world]})
            else:
                blind.append({"spy": d.name, "reason": reason})
    doc = {"schema": SCHEMA, "world": world, "seed": seed, "ticks": ticks, "hash_every": hash_every, "final_hash": final_hash, "spies": spies, "blind": blind, "exempt": exempt, **executor_facts(kernel)}
    json.dumps(doc)  # a record that holds a live object fails here, not silently in a file
    return doc


def _load_arm_child():
    spec = importlib.util.spec_from_file_location("_kit_arm_child", HERE.parent / "arm_child.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["_kit_arm_child"] = module
    spec.loader.exec_module(module)
    return module


def build_pinned_kernel(world: str, seed: int):
    """The same PINNED rule as ``arm_child``: the forced flags, and a run-conditions record that ``require_pinned`` accepts. Returns ``(kernel, verdict, run_id)``."""
    arm = _load_arm_child()
    from tools.test_architecture.rpg_gate_run import build_kernel

    run_id = f"rpgm_cell_{world}_{seed}_{os.getpid()}"
    kernel = build_kernel(world, seed, run_id)
    if getattr(kernel, "_audit_mode", None) is not True or getattr(kernel, "_no_frame_pacing", None) is not True:
        raise RuntimeError("this tree's build_kernel did not force audit_mode and no_frame_pacing")
    pinned_runner = arm._pinned_runner()
    if arm._has_run_conditions_model():
        manifest = Path("data") / "runs" / run_id / "run_manifest.json"
        evidence = pinned_runner.read_manifest(manifest) if manifest.exists() else {}
    else:
        evidence = {"run_conditions": arm._derived_conditions(kernel)}
    return kernel, pinned_runner.require_pinned(evidence, what="this tree's build_kernel").verdict, run_id


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("world")
    ap.add_argument("seed", type=int)
    ap.add_argument("ticks", type=int)
    ap.add_argument("out")
    ap.add_argument("--spies", default="")
    ap.add_argument("--hash-every", type=int, default=1)
    ap.add_argument("--params-sha", default="")
    args = ap.parse_args(argv)
    lib = _library()
    names = [BUILTIN] + [n for n in args.spies.split(",") if n and n != BUILTIN]
    decls = [lib.load(n) for n in names]
    from src.engine.checkpoint import CanonicalStateHasher

    kernel, verdict, run_id = build_pinned_kernel(args.world, args.seed)
    run_dir = Path("data") / "runs" / run_id
    try:
        doc = run_cell(kernel, decls, args.world, args.seed, args.ticks, CanonicalStateHasher.get_hash, args.hash_every, run_dir)
        kernel.shutdown()
        doc["runner"] = verdict
        doc["params_sha"] = args.params_sha
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")
    print(f"cell_probe: ok world={args.world} seed={args.seed} ticks={args.ticks} final_hash={doc['final_hash']} blind={len(doc['blind'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
