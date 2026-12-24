"""The spy API: what a behaviour spy may declare, and the loader that reads a spy file by path.

A spy is one file in this directory, ``<name>.py``, that imports NOTHING from this package (it is loaded by file path from the kit's own tree for both the base and
the head side, so base and head are measured by identical spies) and defines:

    NAME            the spy name, equal to the file stem
    KIND            "patch" (counts calls of apply-path functions) or "reader" (reads the state or a written record at the end)
    PATCH_TARGETS   dotted ``pkg.mod.func`` / ``pkg.mod.Class.method`` paths, patch kind only
    MIN_CALLS       a patch spy with fewer calls than this on a cell is BLIND (a STOP); default 1
    EXEMPT_WORLDS   {world: reason}; a silent spy in such a world is a note carrying the reason, never a STOP
    DATA_FILES      optional: plain names of data files beside the spy that it reads; they are pinned like the spy
    NEEDS_CAUSE_RECORD  optional bool: the spy reads the run's cause record; the job must not set ``cells.cause_record: off``
    make_hooks()    returns an object with ``on_tick(ctx, tick)``, ``on_call(ctx, target, args, kwargs, result)``, ``on_end(ctx) -> rows`` and ``records() -> dict``

``on_end`` is called for reader spies before the kernel shuts down. A spy with NEEDS_CAUSE_RECORD (either kind) gets ``on_end`` after the shutdown instead, with
``ctx.cause_record`` (the file, None when off) and ``ctx.cause_rows`` (the record read by ``cause_record_reader.load``, which refuses an incomplete one).

Rules (rpg-planner review, 2026-12-20):

1. ``on_tick`` runs after the tick's authoritative apply (post-commit state); every hook has read-only access. A spy that writes the kernel or the state is a defect;
   the per-world twin hash catches it.
2. A hook copies plain values, ids and kinds only and never keeps a live state object past the hook, so a record cannot change after the fact and the cell json
   never serialises a live object.
3. Patch spies patch apply-path or main-process functions. ``src/engine/worker_manager.py`` can run a process pool: a target that runs in a worker process shows 0
   calls in the parent. For predation patch the kill/death apply, not the attack decision (which can be refused). A module-level target that another loaded ``src``
   module imported by name is blind (the probe names that module): pick a target that sees every call. A reference held elsewhere (a dict, a closure, a default
   argument) is not seen.
4. A spy exception is counted per spy and is never swallowed into a pass; ``errors > 0`` is a STOP.

One ``ctx`` shape goes to every hook: ``ctx.kernel``, ``ctx.run_dir``, ``ctx.world``, ``ctx.seed``, ``ctx.ticks``, ``ctx.hasher`` (state -> hash string), ``ctx.cause_record``, ``ctx.cause_rows``.
A ``<name>_summary.py`` next to the spy defines ``summarise(cells)`` (``cells`` maps a cell label to that cell's records); stdlib only, importable on CI. It returns
a list of note lines, or a dict with any of the keys ``notes``, ``findings``, ``stops`` (lists of lines). It runs only on a complete base and head matrix.
"""
from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

HERE = Path(__file__).resolve().parent
KINDS = ("patch", "reader")
BUILTIN = "state_hash"
_NAME = re.compile(r"^[a-z][a-z0-9_]*$")


class SpyError(ValueError):
    """A spy file does not meet the API; the message names the spy and the field."""


@dataclass
class Ctx:
    kernel: Any
    run_dir: Optional[Path]
    world: str
    seed: int
    ticks: int
    hasher: Callable[[Any], str]
    cause_record: Optional[Path] = None
    cause_rows: Any = None


@dataclass(frozen=True)
class SummaryResult:
    notes: Tuple[str, ...] = ()
    findings: Tuple[str, ...] = ()
    stops: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SpyDecl:
    name: str
    kind: str
    patch_targets: Tuple[str, ...]
    min_calls: int
    exempt_worlds: Mapping[str, str]
    make_hooks: Callable[[], Any]
    path: Path = field(default=HERE)
    data_files: Tuple[str, ...] = ()
    needs_cause_record: bool = False


def pinned_extras(decl: SpyDecl) -> Dict[str, Path]:
    """The files beside the spy that can change a verdict: its summary file and its declared data files."""
    names = list(decl.data_files)
    if (decl.path.parent / f"{decl.name}_summary.py").is_file():
        names.append(f"{decl.name}_summary.py")
    return {n: decl.path.parent / n for n in sorted(names)}


def available(directory: Path = HERE) -> List[str]:
    """Spy names present in ``directory`` (summary files and private files are not spies)."""
    return sorted(p.stem for p in directory.glob("*.py") if _NAME.match(p.stem) and not p.stem.endswith("_summary"))


def spy_path(name: str, directory: Path = HERE) -> Path:
    if not _NAME.match(name):
        raise SpyError(f"{name!r}: not a valid spy name")
    path = directory / f"{name}.py"
    if not path.is_file():
        raise SpyError(f"{name}: no spy file {path.name} in {directory}")
    return path


def _module(name: str, path: Path, prefix: str) -> Any:
    spec = importlib.util.spec_from_file_location(f"{prefix}{name}", path)
    if spec is None or spec.loader is None:
        raise SpyError(f"{name}: cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load(name: str, directory: Path = HERE) -> SpyDecl:
    """Read and validate one spy file by path."""
    path = spy_path(name, directory)
    mod = _module(name, path, "_kit_spy_")
    if getattr(mod, "NAME", None) != name:
        raise SpyError(f"{name}: NAME must equal the file stem")
    kind = getattr(mod, "KIND", None)
    if kind not in KINDS:
        raise SpyError(f"{name}: KIND must be one of {KINDS}")
    targets = tuple(getattr(mod, "PATCH_TARGETS", ()))
    if kind == "patch" and not targets:
        raise SpyError(f"{name}: a patch spy needs PATCH_TARGETS")
    if kind == "reader" and targets:
        raise SpyError(f"{name}: a reader spy has no PATCH_TARGETS")
    if any(not isinstance(t, str) or t.count(".") < 1 for t in targets):
        raise SpyError(f"{name}: PATCH_TARGETS must be dotted paths")
    min_calls = getattr(mod, "MIN_CALLS", 1)
    if isinstance(min_calls, bool) or not isinstance(min_calls, int) or min_calls < 0:
        raise SpyError(f"{name}: MIN_CALLS must be a non-negative integer")
    exempt: Dict[str, str] = dict(getattr(mod, "EXEMPT_WORLDS", {}))
    if any(not isinstance(w, str) or not isinstance(r, str) or not r.strip() for w, r in exempt.items()):
        raise SpyError(f"{name}: EXEMPT_WORLDS must map a world to a non-empty reason")
    if min_calls == 0 and kind == "patch" and not exempt:
        raise SpyError(f"{name}: MIN_CALLS 0 hides a blind spy; use EXEMPT_WORLDS with a reason instead")
    factory = getattr(mod, "make_hooks", None)
    if not callable(factory):
        raise SpyError(f"{name}: make_hooks() is required")
    data_files = tuple(getattr(mod, "DATA_FILES", ()))
    for item in data_files:
        if not isinstance(item, str) or Path(item).name != item or not (directory / item).is_file():
            raise SpyError(f"{name}: DATA_FILES entry {item!r} must be the plain name of a file beside the spy")
    needs_record = getattr(mod, "NEEDS_CAUSE_RECORD", False)
    if not isinstance(needs_record, bool):
        raise SpyError(f"{name}: NEEDS_CAUSE_RECORD must be True or False")
    return SpyDecl(name, kind, targets, min_calls, exempt, factory, path, data_files, needs_record)


def summary_result(name: str, value: Any) -> SummaryResult:
    """A summary's return value as a ``SummaryResult``: a list is notes; a dict may hold ``notes``, ``findings`` and ``stops``. Anything else is refused."""
    parts = {"notes": value} if isinstance(value, list) else value
    if not isinstance(parts, dict) or set(parts) - {"notes", "findings", "stops"} or any(not isinstance(v, list) or any(not isinstance(x, str) for x in v) for v in parts.values()):
        raise SpyError(f"{name}_summary: summarise must return a list of lines, or a dict of notes, findings and stops lists")
    return SummaryResult(**{k: tuple(v) for k, v in parts.items()})


def load_summary(name: str, directory: Path = HERE) -> Optional[Callable[[Mapping[str, Any]], Any]]:
    path = directory / f"{name}_summary.py"
    if not path.is_file():
        return None
    fn = getattr(_module(f"{name}_summary", path, "_kit_spy_"), "summarise", None)
    if not callable(fn):
        raise SpyError(f"{name}_summary: summarise(cells) is required")
    return fn  # type: ignore[no-any-return]
