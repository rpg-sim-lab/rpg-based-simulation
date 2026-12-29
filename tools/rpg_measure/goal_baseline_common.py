"""Shared parts of the goal-baseline tools (TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS).

Loaded by file path by ``goal_baseline_run.py`` and ``goal_baseline_timing.py``, so it runs against a measured tree that does not hold it. Nothing from
``src`` is imported at module level: ``use_tree`` must run first. The counters read and count only; they pass every call through and restore the originals.
"""
from __future__ import annotations

import importlib
import importlib.util
import json
import os
import struct
import subprocess
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

FOLDER_LIMIT_BYTES = 1_000_000_000
EXPIRY, EVALUATE, DECIDE = 0, 1, 2
_PASS_METHODS = (("evaluate_strategic_intent_with_expiry", EXPIRY), ("evaluate_strategic_intent", EVALUATE))


def use_tree(tree: str) -> Path:
    """Point imports and relative data paths at the measured tree."""
    root = Path(tree).resolve()
    if not (root / "src").is_dir():
        raise SystemExit(f"not a source tree: {root}")
    sys.path.insert(0, str(root))
    os.chdir(root)
    return root


def tree_sha(root: Path) -> str:
    """The measured commit: git's HEAD, or the ``.tree_sha`` file a kit writes into an archived tree."""
    marker = root / ".tree_sha"
    if marker.is_file():
        return marker.read_text(encoding="utf-8").strip()
    return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def new_run_id(label: str) -> str:
    """Unique, because an explicit run id replaces an existing run directory of the same name."""
    return f"{label}_{os.getpid()}_{uuid.uuid4().hex[:8]}"


def new_out_folder(path: str) -> Path:
    out = Path(path).resolve()
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"output folder is not empty, nothing is overwritten: {out}")
    out.mkdir(parents=True, exist_ok=True)
    return out


def folder_bytes(folder: Path) -> int:
    return sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())


def save_moment(state: Any, world: str, path: Path) -> int:
    """One saved moment in ``ScenarioCheckpointer.save``'s file format; returns its size."""
    from src.engine.checkpoint_schema import dump_with_schema

    header: Dict[str, Any] = {"tick": state.tick, "spec_id": world, "rng_checkpoint": state.rng_checkpoint}
    payload, header["schema"] = dump_with_schema(state)
    head = json.dumps(header).encode("utf-8")
    with path.open("xb") as f:
        f.write(struct.pack("<I", len(head)))
        f.write(head)
        f.write(payload)
    return 4 + len(head) + len(payload)


def own_moment(path: str, folder: str) -> Path:
    """The moment file, refused unless it is a plain file of this user inside the given folder (it is unpickled)."""
    raw = Path(path)
    resolved = raw.resolve()
    if raw.is_symlink() or Path(folder).resolve() not in resolved.parents or resolved.stat().st_uid != os.getuid():
        raise SystemExit(f"refusing to unpickle {path}: not this user's plain file inside {folder}")
    return resolved


def load_moment(path: Path) -> tuple[Any, str]:
    """(state, world), with the checks ``ScenarioCheckpointer.restore`` makes."""
    from src.engine.checkpoint_fields import check_group_counter, fill_missing_fields
    from src.engine.checkpoint_schema import check_schema, load_payload, read_header
    from src.engine.checkpoint_senses import check_restored_body_senses

    with path.open("rb") as f:
        header = read_header(f)
        check_schema(header.get("schema"))
        state = load_payload(f.read(), header["schema"])
    fill_missing_fields(state)
    check_group_counter(state)
    check_restored_body_senses(state, path)
    return state, header["spec_id"]


def kernel_for_state(state: Any, run_id: str) -> Any:
    """``rpg_gate_run.build_kernel``'s kernel, around a restored state instead of a compiled world."""
    from src.config.profiles import PROD_SMALL
    from src.engine.executor import LocalSequentialExecutor
    from src.engine.kernel import Kernel
    from src.platform.rng import DeterministicRNG
    from tests.helpers.kernel_pinning import PinnedNormalGovernor

    rng = DeterministicRNG(state.seed)
    if state.rng_checkpoint is not None:
        rng.set_state(state.rng_checkpoint)
    return Kernel(
        PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state, rng,
        governor=PinnedNormalGovernor(), executor=LocalSequentialExecutor(),
        flags={"audit_mode": True, "no_frame_pacing": True}, run_id=run_id,
    )


def shared_tiles(state: Any) -> List[Dict[str, Any]]:
    """Tiles held by two or more objects, grouped as ``HardLawMonitor.check_initial_placement`` groups them (it reports only the first two of a tile)."""
    from src.core.lodging_rules import is_lodged

    objects = [("entity", i, e.navigation.position) for i, e in state.entities.items() if e.lifecycle.active and e.combat.alive and not is_lodged(e)]
    objects += [("building", i, b.position) for i, b in state.buildings.items()]
    objects += [("resource_node", i, n.position) for i, n in state.resource_nodes.items()]
    by_tile: Dict[tuple[int, int], List[List[Any]]] = {}
    for kind, object_id, position in objects:
        by_tile.setdefault((int(position[0]), int(position[1])), []).append([kind, object_id])
    return [{"tile": list(tile), "occupants": held} for tile, held in sorted(by_tile.items()) if len(held) > 1]


def _blocker_win(state: Any, entity: Any, blocker_id: str) -> Dict[str, Any]:
    blocker = next((b for b in entity.strategic.blockers.values() if str(b.id) == blocker_id), None)
    project = entity.strategic.projects.get(entity.strategic.current_project_id)
    return {
        "tick": state.tick, "id": entity.id, "blocker_id": blocker_id,
        "blocker_kind": None if blocker is None else str(getattr(blocker.kind, "value", blocker.kind)),
        "subject": None if blocker is None else str(blocker.subject),
        "project": None if project is None else str(getattr(project.kind, "value", project.kind)),
    }


@contextmanager
def recording_blocker_wins() -> Iterator[List[Dict[str, Any]]]:
    """One row per goal competition that ``resolve_blocker`` wins: the blocker it names and the project held, as the competition saw the body."""
    module = importlib.import_module("src.systems.strategic_systems.intelligence")
    system = module.StrategicIntelligenceSystem
    saved = system.__dict__["evaluate_strategic_intent"]
    evaluate, trace = system.evaluate_strategic_intent, module._trace_goal_choice
    rows: List[Dict[str, Any]] = []
    current: List[Any] = []

    def evaluating(state: Any, entity: Any, *args: Any, **kwargs: Any) -> Any:
        current[:] = [state, entity]
        return evaluate(state, entity, *args, **kwargs)

    def tracing(entity_id: int, tick: int, scores: Any, winner: Any, *rest: Any) -> None:
        if winner is not None and str(getattr(winner.kind, "value", winner.kind)) == "resolve_blocker":
            rows.append(_blocker_win(current[0], current[1], str(winner.target_id)))
        trace(entity_id, tick, scores, winner, *rest)

    try:
        system.evaluate_strategic_intent = staticmethod(evaluating)
        module._trace_goal_choice = tracing
        yield rows
    finally:
        system.evaluate_strategic_intent = saved
        module._trace_goal_choice = trace


class GoalCounts:
    """Per (tick, body): goal passes through the suspension-expiry entry, goal bodies run through ``evaluate_strategic_intent``, and ``decide()`` calls."""

    def __init__(self) -> None:
        self.by_body: Dict[int, Dict[int, List[int]]] = {}
        self.has_decide = False

    def add(self, entity_id: int, tick: int, slot: int) -> None:
        self.by_body.setdefault(entity_id, {}).setdefault(tick, [0, 0, 0])[slot] += 1


def _counted_pass(original: Any, counts: GoalCounts, slot: int) -> Any:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        state = args[0] if args else kwargs["state"]
        entity = args[1] if len(args) > 1 else kwargs["entity"]
        counts.add(entity.id, state.tick, slot)
        return original(*args, **kwargs)

    return wrapper


def _decide_module() -> Optional[Any]:
    if importlib.util.find_spec("src.engine.decision.decide") is None:
        return None
    importlib.import_module("src.engine.tactical")  # binds the name ``decide`` before it is replaced
    return importlib.import_module("src.engine.decision.decide")


@contextmanager
def counting_goal_passes() -> Iterator[GoalCounts]:
    from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem as system

    counts = GoalCounts()
    saved = {name: system.__dict__[name] for name, _ in _PASS_METHODS}
    holders: List[Any] = []
    module = _decide_module()
    original = None if module is None else module.decide
    try:
        for name, slot in _PASS_METHODS:
            setattr(system, name, staticmethod(_counted_pass(getattr(system, name), counts, slot)))
        if original is not None:
            counts.has_decide = True
            wrapped = _counted_decide(original, counts)
            holders = [m for m in list(sys.modules.values()) if getattr(m, "__dict__", {}).get("decide") is original]
            for holder in holders:
                holder.decide = wrapped
        yield counts
    finally:
        for name, value in saved.items():
            setattr(system, name, value)
        for holder in holders:
            holder.decide = original


def _counted_decide(original: Any, counts: GoalCounts) -> Any:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        entity = args[0] if args else kwargs["entity"]
        state = args[1] if len(args) > 1 else kwargs["state"]
        counts.add(entity.id, state.tick, DECIDE)
        return original(*args, **kwargs)

    return wrapper
