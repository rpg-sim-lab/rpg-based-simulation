"""Bodies that repeat one move or pursuit without getting closer (the nightly batch; listed, never an alarm).

The replay holds changes only, so this starts from a recompile of the world and carries values forward. A held move is flagged once when its target
and reason have been the same and its smallest distance to the target has not improved for more than ``STUCK_TICKS``.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Mapping, Optional, Tuple, cast

from src.core.movement_modes import MovementMode
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.candidate_selector import MovementCandidateSelector
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tools.rpg_measure.replay_reader import ReplayError, iter_updates

STUCK_TICKS = 100
EXAMPLES = 3
MOVE = "ENTITY_MOVE"
PURSUING = ("pursuit", "intercept", "bracketing")  # measured to the target body; every other move to its target position
LEFT_OUT = ("kiting", "guard_obligation", "guard_ally")  # these step away, or stay near, on purpose


@dataclass
class Episode:
    """One held move towards one target."""

    key: Tuple[Any, ...]
    best: float
    since: int
    flagged: bool = False


@dataclass
class Body:
    position: Tuple[float, float]
    mode: MovementMode
    work_kind: str
    payload: Mapping[str, Any]
    active: bool = True
    alive: bool = True
    episode: Optional[Episode] = None

    @property
    def task(self) -> Any:
        return SimpleNamespace(work_kind=self.work_kind, payload=self.payload)

    @property
    def navigation(self) -> Any:
        return SimpleNamespace(movement_mode=self.mode)


def _body(position: Any, mode: Any, work_kind: str, payload: Mapping[str, Any]) -> Body:
    return Body((position[0], position[1]), MovementMode(mode), work_kind, payload)


def initial_bodies(world: str, seed: int) -> Dict[int, Body]:
    """The bodies of the world as compiled for ``seed``, before any tick."""
    spec, context = WorldRepository(os.path.join("data", "worlds")).load_world_with_context(world)
    state, _report = WorldCompiler.compile(spec, seed, context=context)
    return {eid: _body(e.navigation.position, e.navigation.movement_mode, e.task.work_kind, e.task.payload) for eid, e in state.entities.items()}


def _added(record: Mapping[str, Any]) -> Body:
    navigation, task = record["navigation"], record["task"]
    body = _body(navigation["position"], navigation["movement_mode"], task["work_kind"], task["payload"])
    body.active, body.alive = record["lifecycle"]["active"], record["combat"]["alive"]
    return body


def _task_changes(body: Body, mode_set: Optional[str], task: Mapping[str, Any]) -> Tuple[Optional[str], Optional[Mapping[str, Any]]]:
    """The work kind and payload this update sets, with a held move ended by the engine's own rule (it runs after the replay is written)."""
    work_kind, payload = task.get("work_kind_set"), task.get("payload_set")
    if body.work_kind != MOVE or mode_set is None:
        return work_kind, payload
    update = EntityUpdate(entity_id=0, navigation=NavigationUpdate(movement_mode_set=MovementMode(mode_set)),
                          task=TaskUpdate(work_kind_set=work_kind, payload_set=None if payload is None else dict(payload)))
    ended = MovementCandidateSelector.end_overwritten_move(cast(Any, body), update)
    if ended is update or ended.task is None:
        return work_kind, payload
    return ended.task.work_kind_set, ended.task.payload_set


def _apply(body: Body, changes: Mapping[str, Any]) -> None:
    mode_set = (changes.get("navigation") or {}).get("movement_mode_set")
    work_kind, payload = _task_changes(body, mode_set, changes.get("task") or {})
    if work_kind is not None:
        body.work_kind = work_kind
    if payload is not None:
        body.payload = payload
    if mode_set is not None:
        body.mode = MovementMode(mode_set)
    if changes.get("new_position"):
        body.position = (changes["new_position"][0], changes["new_position"][1])
    if changes.get("active") is not None:
        body.active = changes["active"]
    alive = (changes.get("combat") or {}).get("alive_set")
    if alive is not None:
        body.alive = alive


def _apply_tick(bodies: Dict[int, Body], update: Mapping[str, Any]) -> None:
    """In the apply path's order: changes to standing bodies (an unknown id is ignored there too), then removals, then adds."""
    for eid, changes in (update.get("entity_updates") or {}).items():
        body = bodies.get(int(eid))
        if body is not None:
            _apply(body, changes)
    for eid in update.get("entities_remove") or []:
        bodies.pop(eid, None)
    for record in update.get("entities_add") or []:
        bodies[record["id"]] = _added(record)


def _aim(body: Body, bodies: Mapping[int, Body]) -> Optional[Tuple[Tuple[Any, ...], Tuple[float, float]]]:
    """``(what the move is towards, where that is now)``, or None when the body holds no move this check reads."""
    if not (body.active and body.alive) or body.work_kind != MOVE:
        return None
    kind = MovementCandidateSelector.tracked_move_kind(cast(Any, body))
    if kind in LEFT_OUT:
        return None
    reason, target_id = body.payload.get("reason"), body.payload.get("target_id")
    target = bodies.get(target_id) if target_id is not None else None
    if kind in PURSUING and reason not in MovementCandidateSelector.FLIGHT_REASONS and target is not None and target.active and target.alive:
        return (reason, target_id), target.position
    point = body.payload.get("target_position")
    if point is None:
        return None
    return (reason, target_id, point[0], point[1]), (point[0], point[1])


def _observe(tick: int, eid: int, body: Body, bodies: Mapping[int, Body]) -> Optional[List[Any]]:
    """``[body, tick, target, reason]`` the first time this episode has gone too long without getting closer."""
    aim = _aim(body, bodies)
    if aim is None:
        body.episode = None
        return None
    key, goal = aim
    distance = abs(body.position[0] - goal[0]) + abs(body.position[1] - goal[1])
    episode = body.episode
    if episode is None or episode.key != key:
        body.episode = Episode(key, distance, tick)
    elif distance < episode.best:
        episode.best, episode.since = distance, tick
    elif not episode.flagged and tick - episode.since > STUCK_TICKS:
        episode.flagged = True
        return [eid, tick, key[1] if len(key) == 2 else list(goal), key[0]]  # a two-part key is a pursuit of a body
    return None


def check_manifest(run_dir: Path) -> None:
    path = run_dir / "manifest.json"
    if not path.is_file():
        raise ReplayError("the run wrote no replay manifest")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    dropped = manifest.get("metrics", {}).get("dropped_events")
    if manifest.get("status") != "COMPLETED" or dropped != 0:
        raise ReplayError(f"the replay is not complete: status {manifest.get('status')}, {dropped} dropped record(s)")


def walk(run_dir: Path, bodies: Dict[int, Body], ticks: int) -> List[List[Any]]:
    """Every flagged ``[body, tick, target, reason]``; ``bodies`` ends as the replay leaves them. A replay with a tick missing is refused."""
    check_manifest(run_dir)
    found: List[List[Any]] = []
    seen = 0
    for tick, update in iter_updates(run_dir):
        seen += 1
        _apply_tick(bodies, update)
        for eid, body in bodies.items():
            hit = _observe(tick, eid, body, bodies)
            if hit is not None:
                found.append(hit)
    if seen != ticks:
        raise ReplayError(f"the replay holds {seen} tick(s) of {ticks}")
    return found


def repeated_moves(run_artifacts: Any) -> Dict[str, Any]:
    """``{count, examples}``, or ``{not_read}``: a replay that cannot be read is never a count of zero."""
    try:
        bodies = initial_bodies(run_artifacts.world, run_artifacts.seed)
        found = walk(Path(run_artifacts.run_dir), bodies, run_artifacts.ticks)
    except (ReplayError, OSError, KeyError, TypeError, ValueError, AttributeError, IndexError, RuntimeError) as exc:
        return {"not_read": f"{type(exc).__name__}: {exc}"}
    return {"count": len(found), "examples": found[:EXAMPLES]}
