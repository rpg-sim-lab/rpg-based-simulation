"""Base run of the goal baseline: goal-choice trace on, goal passes counted, blocker wins, saved moments and their shared tiles, body kinds and a life timeline; and the 60-day time sample.

    python -B tools/rpg_measure/goal_baseline_run.py run --tree <tree> --world sandbox_world --seed 42 --out <new folder> [--check-trace-hash]
    python -B tools/rpg_measure/goal_baseline_run.py sixty-day --tree <tree> --world sandbox_world --seed 42

The kernel is ``tools.test_architecture.rpg_gate_run.build_kernel``'s, from the measured tree. The run directory is written
under that tree's ``data/runs``; its ``goal_choice_trace.jsonl`` is copied into the out folder. Report: ``goal_baseline_report.py``.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

TICKS = 7200
MOMENTS = 30
MOMENT_SEED = 20261225
PLACE_EVERY = 200
MEAL_DROP = 10.0
SIXTY_DAY_TICKS = 144_000


def _common() -> Any:
    name = "_goal_baseline_common"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().with_name("goal_baseline_common.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def draw_moment_ticks(ticks: int = TICKS, count: int = MOMENTS, seed: int = MOMENT_SEED) -> List[int]:
    return sorted(random.Random(seed).sample(range(ticks), count))


def body_record(entity: Any, tick: int) -> Dict[str, Any]:
    identity = entity.identity
    return {
        "id": entity.id, "kind": entity.kind, "role": int(identity.role), "occupation": identity.occupation, "faction": int(identity.faction),
        "archetype_id": identity.properties.get("archetype_id"), "first_tick": tick, "removed_tick": None, "alive_ticks": 0,
    }


def _project_kind(entity: Any) -> Optional[str]:
    project = entity.strategic.projects.get(entity.strategic.current_project_id)
    return None if project is None else str(getattr(project.kind, "value", project.kind))


def _snapshot(entity: Any) -> Dict[str, Any]:
    return {
        "alive": bool(entity.combat.alive and entity.lifecycle.active), "hp": entity.combat.hp, "hunger": entity.biological.hunger,
        "sleep": entity.biological.sleep_debt, "goal": _project_kind(entity), "region": entity.navigation.region_id, "resting": False,
    }


def body_events(tick: int, entity: Any, before: Optional[Dict[str, Any]], now: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The timeline rows of one body between two states: where it went and what happened to it."""
    rows: List[Dict[str, Any]] = []

    def row(kind: str, **data: Any) -> None:
        rows.append({"tick": tick, "id": entity.id, "type": kind, **data})

    position = [round(c, 1) for c in entity.navigation.position]
    if before is None or now["region"] != before["region"] or tick % PLACE_EVERY == 0:
        row("place", pos=position, region=now["region"])
    if before is None or now["goal"] != before["goal"]:
        row("goal", goal=now["goal"])
    if before is None:
        return rows
    if now["hp"] < before["hp"]:
        row("hurt", damage=before["hp"] - now["hp"], hp=now["hp"], by=entity.combat.last_attacker_id)
    if before["hunger"] - now["hunger"] >= MEAL_DROP:
        row("ate", hunger=round(now["hunger"], 1))
    now["resting"] = now["sleep"] < before["sleep"]
    if now["resting"] and not before["resting"]:
        row("rest", sleep_debt=round(before["sleep"], 1), pos=position)
    if before["alive"] and not now["alive"]:
        record = entity.lifecycle.death_record
        cause = None if record is None else str(getattr(record.cause, "value", record.cause))
        row("died", cause=cause, by=None if record is None else record.last_attacker_id, pos=position)
    return rows


class LifeLog:
    """Body kinds (newborns and removed bodies included) and the timeline, read from each tick's state."""

    def __init__(self, sink: Any) -> None:
        self.bodies: Dict[int, Dict[str, Any]] = {}
        self._last: Dict[int, Dict[str, Any]] = {}
        self._sink = sink

    def read(self, state: Any) -> None:
        for entity_id, entity in state.entities.items():
            body = self.bodies.setdefault(entity_id, body_record(entity, state.tick))
            now = _snapshot(entity)
            body["alive_ticks"] += int(now["alive"])
            for row in body_events(state.tick, entity, self._last.get(entity_id), now):
                self._sink.write(json.dumps(row) + "\n")
            self._last[entity_id] = now
        for entity_id in [i for i in self._last if i not in state.entities]:
            self.bodies[entity_id]["removed_tick"] = state.tick
            del self._last[entity_id]


class MomentSaver:
    def __init__(self, out: Path, world: str, ticks: List[int]) -> None:
        self.folder, self.world, self.ticks, self.saved = out, world, set(ticks), []
        self.shared: Dict[int, List[Dict[str, Any]]] = {}
        (out / "moments").mkdir()

    def offer(self, state: Any) -> None:
        common = _common()
        if state.tick not in self.ticks:
            return
        path = self.folder / "moments" / f"moment_{state.tick:05d}.ckpt"
        size = common.save_moment(state, self.world, path)
        if not self.saved:
            print(f"first saved moment: {size} bytes ({len(self.ticks)} to save)", flush=True)
            if common.folder_bytes(self.folder) + size * (len(self.ticks) - 1) > common.FOLDER_LIMIT_BYTES:
                raise SystemExit(f"the folder would pass {common.FOLDER_LIMIT_BYTES} bytes: stopped after the first moment")
        elif common.folder_bytes(self.folder) > common.FOLDER_LIMIT_BYTES:
            raise SystemExit(f"the folder passed {common.FOLDER_LIMIT_BYTES} bytes")
        self.saved.append(state.tick)
        self.shared[state.tick] = common.shared_tiles(state)


def _kernel(world: str, seed: int, label: str, trace: bool) -> tuple[Any, str]:
    from src.observability.config import ObservabilityConfig, ObservabilityMode
    from tools.test_architecture.rpg_gate_run import build_kernel

    ObservabilityConfig.set_flag_override("OBS_GOAL_CHOICE_TRACE", trace)
    if trace and ObservabilityConfig.get_mode() == ObservabilityMode.OFF:
        raise SystemExit("observability mode is OFF: no trace would be written")
    run_id = _common().new_run_id(label)
    return build_kernel(world, seed, run_id), run_id


def _traced_run(args: argparse.Namespace, out: Path) -> Dict[str, Any]:
    common = _common()
    kernel, run_id = _kernel(args.world, args.seed, f"goalbase_{args.world}_{args.seed}", trace=True)
    saver = MomentSaver(out, args.world, draw_moment_ticks(args.ticks, args.moments))
    run_dir = Path("data", "runs", run_id).resolve()
    with (out / "timeline.jsonl").open("w", encoding="utf-8") as sink, common.counting_goal_passes() as counts, common.recording_blocker_wins() as blocker_wins:
        log = LifeLog(sink)
        try:
            for _ in range(args.ticks):
                state = kernel.state
                saver.offer(state)
                log.read(state)
                kernel.tick_once()
            log.read(kernel.state)
        finally:
            result = kernel.shutdown()
    (out / "bodies.json").write_text(json.dumps(log.bodies), encoding="utf-8")
    (out / "passes.json").write_text(json.dumps(counts.by_body), encoding="utf-8")
    (out / "blocker_wins.json").write_text(json.dumps(blocker_wins), encoding="utf-8")
    (out / "shared_tiles.json").write_text(json.dumps(saver.shared), encoding="utf-8")
    shutil.copy2(run_dir / "goal_choice_trace.jsonl", out / "goal_choice_trace.jsonl")  # survives the deletion of the measured tree
    summary = json.loads((run_dir / "goal_choice_trace_summary.json").read_text(encoding="utf-8"))
    return {
        "run_id": run_id, "trace_summary": summary, "moment_ticks": saver.saved,
        "final_hash": result.final_hash, "has_decide": counts.has_decide,
    }


def _plain_hash(args: argparse.Namespace) -> Dict[str, Any]:
    """The same run with the trace off and nothing wrapped."""
    kernel, run_id = _kernel(args.world, args.seed, f"goalplain_{args.world}_{args.seed}", trace=False)
    try:
        for _ in range(args.ticks):
            kernel.tick_once()
    finally:
        result = kernel.shutdown()
    return {"run_id": run_id, "final_hash": result.final_hash}


def run(args: argparse.Namespace) -> int:
    common = _common()
    out = common.new_out_folder(args.out)
    root = common.use_tree(args.tree)
    doc = {"world": args.world, "seed": args.seed, "ticks": args.ticks, "tree": str(root), "sha": common.tree_sha(root), **_traced_run(args, out)}
    if args.check_trace_hash:
        plain = _plain_hash(args)
        doc["plain"] = plain
        doc["hash_equal"] = plain["final_hash"] == doc["final_hash"]
    (out / "run.json").write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(doc, sort_keys=True))
    return 1 if doc.get("hash_equal") is False else 0


def sixty_day(args: argparse.Namespace) -> int:
    common = _common()
    root = common.use_tree(args.tree)
    kernel, run_id = _kernel(args.world, args.seed, f"goalsixty_{args.world}_{args.seed}", trace=False)
    bodies = len(kernel.state.entities)
    blocks: List[float] = []
    block = max(1, args.ticks // 10)
    try:
        for done in range(0, args.ticks, block):
            start = time.perf_counter()
            for _ in range(min(block, args.ticks - done)):
                kernel.tick_once()
            blocks.append(round(time.perf_counter() - start, 3))
    finally:
        kernel.shutdown()
    total = sum(blocks)
    last_half_rate = sum(blocks[len(blocks) // 2:]) / (args.ticks - block * (len(blocks) // 2))
    shutil_free = shutil.disk_usage(root).free
    print(json.dumps({
        "world": args.world, "seed": args.seed, "sha": common.tree_sha(root), "run_id": run_id, "ticks": args.ticks, "bodies_at_start": bodies,
        "bodies_at_end": len(kernel.state.entities), "seconds": round(total, 2), "block_seconds": blocks,
        "extrapolated_144000_seconds": round(total * SIXTY_DAY_TICKS / args.ticks),
        "extrapolated_144000_seconds_at_last_half_rate": round(last_half_rate * SIXTY_DAY_TICKS), "disk_free_bytes": shutil_free,
    }, sort_keys=True))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--tree", required=True)
    common.add_argument("--world", required=True)
    common.add_argument("--seed", type=int, required=True)
    r = sub.add_parser("run", parents=[common])
    r.add_argument("--out", required=True)
    r.add_argument("--ticks", type=int, default=TICKS)
    r.add_argument("--moments", type=int, default=MOMENTS)
    r.add_argument("--check-trace-hash", action="store_true")
    s = sub.add_parser("sixty-day", parents=[common])
    s.add_argument("--ticks", type=int, default=4800)
    args = parser.parse_args(argv)
    return run(args) if args.cmd == "run" else sixty_day(args)


if __name__ == "__main__":
    sys.exit(main())
