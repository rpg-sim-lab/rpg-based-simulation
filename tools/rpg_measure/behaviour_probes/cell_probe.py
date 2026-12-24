"""One behaviour-kit cell: build the pinned kernel, run it with spy plugins, write ONE json and exit 0.

``python cell_probe.py <world> <seed> <ticks> <out.json> [--spies a,b] [--hash-every N] [--params-sha S] [--recording on|off] [--cause-record DIR]``. It is run from the kit's own tree with the ARM'S tree as
the working directory and on PYTHONPATH; it loads the spy library by file path from its own directory, so base and head are measured by identical spies. Only the
patch targets resolve inside each arm tree. ``state_hash`` is always on. A blind spy is recorded in ``blind``, never dropped; a spy exception is counted in
``errors`` with its first texts, never swallowed. ``--recording off`` sets observability OFF and ``no_replay``; OFF writes no run manifest, so the pinned verdict is then
read from the live kernel and ``runner_source`` says so. ``--cause-record DIR`` (an empty directory) has the run write its cause record there; a missing or incomplete
record is reported in ``cause_record.error``, never read as zero rows. Exit 0 means a json was written, not that the cell is clean; the cells stage judges the json.
"""
from __future__ import annotations

import argparse
from collections import Counter
import contextlib
import functools
import importlib
import importlib.util
import inspect
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

HERE = Path(__file__).resolve().parent
SCHEMA = 1
MAX_ERROR_TEXTS = 5
SOURCE_ROOT = "src"
OFF_ENV = ("SIM_OBS_MODE", "RPG_OBS_MODE")
CAUSE_ENV = ("OBS_CAUSE_RECORD_DIR", "SIM_OBS_CAUSE_RECORD_DIR", "RPG_OBS_CAUSE_RECORD_DIR")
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
        self.bypassed: List[str] = []
        self.rows: Any = None  # what on_end returned

    def guard(self, label: str, fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - counted, reported, never a pass
            self.errors += 1
            if len(self.error_texts) < MAX_ERROR_TEXTS:
                self.error_texts.append(f"{label}: {type(exc).__name__}: {exc}")
            return None

    def call_hook(self, label: str, name: str, *args: Any) -> Any:
        """``hooks.<name>(*args)`` under ``guard``; a hook the spy lacks is counted as an error too."""
        return self.guard(label, lambda: getattr(self.hooks, name)(*args))


def by_name_importers(owner: Any, original: Any, root: str = SOURCE_ROOT) -> List[str]:
    """``module.name`` of every other loaded ``root.*`` global that is ``original``: a call through it never reaches a patch on ``owner``."""
    if not inspect.ismodule(owner):
        return []  # a class target is looked up on the class at call time
    hits = []
    for modname, module in list(sys.modules.items()):
        if module is None or module is owner or not (modname == root or modname.startswith(root + ".")):
            continue
        hits += [f"{modname}.{name}" for name, value in list(vars(module).items()) if value is original]
    return sorted(hits)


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
            st.bypassed += [f"{target} is also held as {hit} (imported by name), so calls through it are not counted" for hit in by_name_importers(owner, original)]

            def make(st=st, target=target, original=original):
                def wrapper(*args, **kwargs):
                    result = original(*args, **kwargs)
                    st.calls[target] += 1
                    st.guard(f"on_call {target}", lambda: st.hooks.on_call(ctx, target, args, kwargs, result))
                    return result
                return wrapper

            raw = vars(owner).get(attr) if inspect.isclass(owner) else None
            wrapper = make()
            setattr(owner, attr, staticmethod(wrapper) if isinstance(raw, staticmethod) else wrapper)
            put_back = raw if isinstance(raw, staticmethod) else original  # the descriptor itself, or the class attribute becomes a plain function
            undo.append(functools.partial(setattr, owner, attr, put_back))
    return undo


def executor_facts(kernel) -> Dict[str, str]:
    ex = getattr(kernel, "_executor", None)
    name = f"{type(ex).__module__}.{type(ex).__qualname__}" if ex is not None else "none"
    pool = getattr(ex, "_pool", None) or getattr(ex, "pool", None)
    pool_name = type(pool).__name__ if pool is not None else ""
    return {"executor": name, "pool_kind": "process" if "Process" in name or "Process" in pool_name else "thread" if "Thread" in name or "Thread" in pool_name else "none"}


def _load_reader():
    spec = importlib.util.spec_from_file_location("_kit_cause_record_reader", HERE.parent / "cause_record_reader.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["_kit_cause_record_reader"] = module
    spec.loader.exec_module(module)
    return module


def _kind(side: Dict[str, Any]) -> str:
    return f"{side['species']}/{side['culture']}"


def death_tally(deaths: Dict[str, Any]) -> Dict[str, Any]:
    """The reader's four numbers, and its death rows grouped by cause, victim and killer kind (no second count of anything)."""
    joint: Counter = Counter()
    for row in deaths["deaths"]:
        killer = row["killer"]
        name = "none" if killer is None else "unknown" if killer["species"] is None else _kind(killer)
        joint[(row["cause"], _kind(row), name)] += 1
    return {**{k: deaths[k] for k in ("total", "by_cause", "by_victim", "by_killer")}, "rows": [[*key, n] for key, n in sorted(joint.items())]}


def read_cause_record(directory: Path):
    """``(facts for the cell json, file, record)``; the reader refuses an incomplete record, and no file is an error, never an empty record."""
    tree = {"tree_has_record": Path("src/observability/cause_record.py").is_file()}  # the probe runs inside the tree it measures
    files = sorted(directory.glob("cause_record_*.jsonl"))
    if len(files) != 1:
        why = "no record file was written (a tree older than the cause record writes none)" if not files else f"{len(files)} record files in one cell's directory"
        return {**tree, "error": why}, None, None
    facts: Dict[str, Any] = {**tree, "file": files[0].name, "bytes": files[0].stat().st_size}
    try:
        reader = _load_reader()
        record = reader.load(str(files[0]))
        facts["deaths"] = death_tally(reader.deaths(record))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return {**facts, "error": str(exc)}, None, None
    return facts, files[0], record


def run_cell(kernel, decls: Sequence[Any], world: str, seed: int, ticks: int, hasher: Callable[[Any], str], hash_every: int = 1, run_dir: Optional[Path] = None, resolve=resolve_callable,
             close: Optional[Callable[[], None]] = None, cause_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Drive an already pinned kernel; returns the cell record (no file is written here). ``close`` runs after the final hash and the body count, so that a
    cause record has its footer when the spies that need it are asked for their rows."""
    ctx = type("Ctx", (), {})()
    ctx.kernel, ctx.run_dir, ctx.world, ctx.seed, ctx.ticks, ctx.hasher = kernel, run_dir, world, seed, ticks, hasher
    ctx.cause_record, ctx.cause_rows = None, None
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
                st.call_hook(f"on_tick {tick}", "on_tick", ctx, tick)
        for st in states:
            if st.decl.kind == "reader" and not st.decl.needs_cause_record:
                st.rows = st.call_hook("on_end", "on_end", ctx)
        final_hash = hasher(kernel.state)
        bodies = len(getattr(kernel.state, "entities", {}) or {})
    finally:
        for fn in reversed(undo):
            fn()
    if close is not None:
        close()
    cause: Optional[Dict[str, Any]] = None
    if cause_dir is not None:
        cause, ctx.cause_record, ctx.cause_rows = read_cause_record(cause_dir)
    for st in states:
        if st.decl.needs_cause_record:
            if ctx.cause_rows is None:
                st.unresolved.append("needs the cause record and there is none")
            else:
                st.rows = st.call_hook("on_end", "on_end", ctx)
    spies: Dict[str, Any] = {}
    blind: List[Dict[str, str]] = []
    exempt: List[Dict[str, str]] = []
    for st in states:
        d = st.decl
        records = st.guard("records", st.hooks.records) or {}
        spies[d.name] = {"records": records, "calls": dict(st.calls), "errors": st.errors, "error_texts": st.error_texts}
        why: List[str] = [f"target did not resolve or was not patched: {u}" for u in st.unresolved] + st.bypassed
        if d.kind == "patch" and sum(st.calls.values()) < d.min_calls:
            why.append(f"{sum(st.calls.values())} calls, fewer than min_calls {d.min_calls}")
        if d.kind == "reader" and bodies and not (st.rows or records):
            why.append("returned no rows on a cell with bodies")
        is_exempt = bool(d.exempt_worlds.get(world)) and not st.unresolved and not st.bypassed
        for reason in why:
            if is_exempt:
                exempt.append({"spy": d.name, "reason": reason, "exempt": d.exempt_worlds[world]})
            else:
                blind.append({"spy": d.name, "reason": reason})
    doc = {"schema": SCHEMA, "world": world, "seed": seed, "ticks": ticks, "hash_every": hash_every, "final_hash": final_hash, "spies": spies, "blind": blind, "exempt": exempt, **executor_facts(kernel)}
    if cause is not None:
        doc["cause_record"] = cause
    json.dumps(doc)  # a record that holds a live object fails here, not silently in a file
    return doc


def _load_arm_child():
    spec = importlib.util.spec_from_file_location("_kit_arm_child", HERE.parent / "arm_child.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["_kit_arm_child"] = module
    spec.loader.exec_module(module)
    return module


def apply_settings(recording: bool, cause_dir: Optional[Path]) -> None:
    """The environment of one cell, set before ``src`` is imported. An inherited cause record directory is dropped."""
    for key in CAUSE_ENV:
        os.environ.pop(key, None)
    if cause_dir is not None:
        os.environ[CAUSE_ENV[0]] = str(cause_dir)
    if not recording:
        for key in OFF_ENV:
            os.environ[key] = "OFF"


@contextlib.contextmanager
def forced_no_replay(recording: bool):
    """With recording off, every kernel built inside also gets ``no_replay``: the OFF variables alone keep the replay chunks, and ``build_kernel`` takes no flags."""
    if recording:
        yield
        return
    from src.engine import kernel as kernel_module

    kernel_cls: Any = kernel_module.Kernel  # typed Any: the constructor is replaced for the length of the block
    original = kernel_cls.__init__

    def init(self, *args, **kwargs):
        kwargs["flags"] = {**(kwargs.get("flags") or {}), "no_replay": True}
        return original(self, *args, **kwargs)

    kernel_cls.__init__ = init
    try:
        yield
    finally:
        kernel_cls.__init__ = original


def build_pinned_kernel(world: str, seed: int, recording: bool = True):
    """The same PINNED rule as ``arm_child``: the forced flags, and a run-conditions record that ``require_pinned`` accepts. Returns
    ``(kernel, verdict, run_id, source)``; ``source`` is where the run conditions came from."""
    arm = _load_arm_child()
    from tools.test_architecture.rpg_gate_run import build_kernel

    run_id = f"rpgm_cell_{world}_{seed}_{os.getpid()}"
    with forced_no_replay(recording):
        kernel = build_kernel(world, seed, run_id)
    if not recording and getattr(kernel, "_no_replay", None) is not True:
        raise RuntimeError("recording is off but the kernel did not take no_replay")
    if getattr(kernel, "_audit_mode", None) is not True or getattr(kernel, "_no_frame_pacing", None) is not True:
        raise RuntimeError("this tree's build_kernel did not force audit_mode and no_frame_pacing")
    pinned_runner = arm._pinned_runner()
    manifest = Path("data") / "runs" / run_id / "run_manifest.json"
    if arm._has_run_conditions_model() and (recording or manifest.exists()):
        source, evidence = "manifest", pinned_runner.read_manifest(manifest) if manifest.exists() else {}
    else:  # a tree with no record model, or observability OFF, which writes no manifest
        source, evidence = "derived_from_kernel", {"run_conditions": arm._derived_conditions(kernel)}
    return kernel, pinned_runner.require_pinned(evidence, what="this tree's build_kernel").verdict, run_id, source


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("world")
    ap.add_argument("seed", type=int)
    ap.add_argument("ticks", type=int)
    ap.add_argument("out")
    ap.add_argument("--spies", default="")
    ap.add_argument("--hash-every", type=int, default=1)
    ap.add_argument("--params-sha", default="")
    ap.add_argument("--recording", choices=("on", "off"), default="on")
    ap.add_argument("--cause-record", type=Path, default=None)
    args = ap.parse_args(argv)
    lib = _library()
    names = [BUILTIN] + [n for n in args.spies.split(",") if n and n != BUILTIN]
    decls = [lib.load(n) for n in names]
    recording = args.recording == "on"
    cause_dir = args.cause_record.resolve() if args.cause_record else None
    apply_settings(recording, cause_dir)
    from src.engine.checkpoint import CanonicalStateHasher

    kernel, verdict, run_id, source = build_pinned_kernel(args.world, args.seed, recording)
    run_dir = Path("data") / "runs" / run_id
    try:
        doc = run_cell(kernel, decls, args.world, args.seed, args.ticks, CanonicalStateHasher.get_hash, args.hash_every, run_dir, close=kernel.shutdown, cause_dir=cause_dir)
        doc["runner"], doc["runner_source"], doc["recording"] = verdict, source, args.recording
        doc["params_sha"] = args.params_sha
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")
    print(f"cell_probe: ok world={args.world} seed={args.seed} ticks={args.ticks} final_hash={doc['final_hash']} blind={len(doc['blind'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
