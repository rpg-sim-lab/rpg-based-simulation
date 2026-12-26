"""Time one whole tick from saved moments, on two trees from the same state.

    python -B tools/rpg_measure/goal_baseline_timing.py tick --tree <tree> --folder <run folder> --moment <file> [...] [--load-only]
    python -B tools/rpg_measure/goal_baseline_timing.py run --base-tree <tree> --new-tree <tree> --folder <run folder> [--folder ...] --out times.jsonl
    python3 tools/rpg_measure/goal_baseline_timing.py summarise --times times.jsonl --out timing.md

``tick`` prints one JSON line per moment: warm-up on one loaded copy, the time of one tick on a second, the goal-pass count on a third (so no counter is in
the timed tick). A moment is unpickled only from this user's own ``--folder``. ``run`` alternates the trees' order over the repeats.
"""
from __future__ import annotations

import argparse
import gc
import importlib.util
import json
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

REPEATS = 5
LIMIT = 2.0
FIGHT_DISTANCE = 2
KNOWN_PR2_FIGURES = "+31% / +48% / +37%"


def _common() -> Any:
    name = "_goal_baseline_common"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().with_name("goal_baseline_common.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def moment_label(positions: Sequence[tuple], hostile_pair: Any, town_tiles: Any) -> str:
    """"fight" when two living hostile bodies are within FIGHT_DISTANCE tiles; else "town" when at least half the living bodies stand on town tiles; else "open"."""
    for i, a in enumerate(positions):
        for j in range(i + 1, len(positions)):
            distance = abs(a[0] - positions[j][0]) + abs(a[1] - positions[j][1])
            if distance <= FIGHT_DISTANCE and hostile_pair(i, j, distance):
                return "fight"
    in_town = sum((int(x), int(y)) in town_tiles for x, y in positions)
    return "town" if positions and 2 * in_town >= len(positions) else "open"


def _label(state: Any) -> str:
    from src.content_semantics.faction import are_entities_hostile
    from src.content_semantics.relation import RelationContext

    living = [e for _, e in sorted(state.entities.items()) if e.combat.alive and e.lifecycle.active]
    return moment_label(
        [e.navigation.position for e in living],
        lambda i, j, d: are_entities_hostile(living[i], living[j], RelationContext(distance=d, combat_engaged=True)),
        state.town_tiles,
    )


def _one_tick(path: Path, label: str) -> tuple[float, Any, str]:
    """Load a fresh copy and run one tick; returns (seconds, the state loaded, run id)."""
    common = _common()
    state, world = common.load_moment(path)
    run_id = common.new_run_id(f"goaltick_{world}_{label}")
    kernel = common.kernel_for_state(state, run_id)
    try:
        gc.collect()
        start = time.perf_counter()
        kernel.tick_once()
        seconds = time.perf_counter() - start
    finally:
        kernel.shutdown()
    return seconds, state, run_id


def measure(path: Path, load_only: bool) -> Dict[str, Any]:
    common = _common()
    if load_only:
        _, state, run_id = _one_tick(path, "load")
        return {"moment": str(path), "tick": state.tick, "loaded": True, "run_ids": [run_id]}
    _, _, warm_id = _one_tick(path, "warm")
    seconds, state, timed_id = _one_tick(path, "timed")
    with common.counting_goal_passes() as counts:
        _, _, counted_id = _one_tick(path, "count")
    passed = [b for b, ticks in counts.by_body.items() if any(c[common.EVALUATE] for c in ticks.values())]
    decide = sum(c[common.DECIDE] for ticks in counts.by_body.values() for c in ticks.values())
    return {
        "moment": str(path), "tick": state.tick, "seconds": seconds, "label": _label(state),
        "bodies_alive": sum(e.combat.alive and e.lifecycle.active for e in state.entities.values()),
        "bodies_goal_pass": len(passed), "decide_calls": decide if counts.has_decide else None, "run_ids": [warm_id, timed_id, counted_id],
    }


def tick_command(args: argparse.Namespace) -> int:
    common = _common()
    moments = [common.own_moment(m, args.folder) for m in args.moment]
    root = common.use_tree(args.tree)
    sha = common.tree_sha(root)
    for path in moments:
        print("GOALTICK " + json.dumps({"sha": sha, **measure(path, args.load_only)}, sort_keys=True), flush=True)
    return 0


def tree_order(repeat: int, base: str, new: str) -> List[tuple[str, str]]:
    pair = [("base", base), ("new", new)]
    return pair if repeat % 2 == 0 else pair[::-1]


def run_command(args: argparse.Namespace) -> int:
    out = Path(args.out).resolve()
    with out.open("x", encoding="utf-8") as sink:
        for repeat in range(args.repeats):
            for folder in args.folder:
                moments = sorted(str(p) for p in (Path(folder).resolve() / "moments").glob("moment_*.ckpt"))
                if not moments:
                    raise SystemExit(f"no saved moments under {folder}")
                for side, tree in tree_order(repeat, args.base_tree, args.new_tree):
                    command = [sys.executable, "-B", str(Path(__file__).resolve()), "tick", "--tree", tree, "--folder", str(Path(folder).resolve()), "--moment", *moments]
                    child = subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True)
                    for line in child.stdout.splitlines():
                        if line.startswith("GOALTICK "):
                            sink.write(json.dumps({"side": side, "repeat": repeat, **json.loads(line[len("GOALTICK "):])}) + "\n")
                    sink.flush()
                    print(f"repeat {repeat} {side} {folder}: {len(moments)} moments", flush=True)
    return 0


def summarise_rows(rows: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """One entry per moment: the median seconds of each side and the descriptive fields."""
    grouped: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        grouped[row["moment"]][row["side"]].append(row)
    out = []
    for moment in sorted(grouped):
        sides = grouped[moment]
        if set(sides) != {"base", "new"} or len(sides["base"]) != len(sides["new"]):
            raise ValueError(f"{moment}: the two trees do not have the same repeats")
        entry: Dict[str, Any] = {"moment": moment, "repeats": len(sides["base"]), "label": sides["base"][0]["label"], "tick": sides["base"][0]["tick"]}
        for side, side_rows in sides.items():
            entry[side] = statistics.median(r["seconds"] for r in side_rows)
            entry[f"{side}_passes"] = side_rows[0]["bodies_goal_pass"]
        out.append(entry)
    return out


def render_summary(entries: Sequence[Dict[str, Any]]) -> str:
    groups = {"all": list(entries)}
    for entry in entries:
        groups.setdefault(entry["label"], []).append(entry)
    lines = ["# One tick from saved moments: base against new", "", "Median of the repeats per moment, then summed. Labels are read from the saved state.", "",
             "| moments | n | base ms | new ms | new/base | bodies with a goal pass, base | new |", "|---|---|---|---|---|---|---|"]
    for name, group in groups.items():
        base, new = sum(e["base"] for e in group), sum(e["new"] for e in group)
        lines.append(f"| {name} | {len(group)} | {1000 * base:.1f} | {1000 * new:.1f} | {new / base:.2f} |"
                     f" {sum(e['base_passes'] for e in group)} | {sum(e['new_passes'] for e in group)} |")
    ratio = sum(e["new"] for e in entries) / sum(e["base"] for e in entries)
    lines += ["", f"This covers only the \"at most twice\" limit: the summed ratio is {ratio:.2f}, {'within' if ratio <= LIMIT else 'OVER'} {LIMIT:.0f}."
              f" It stands beside PR 2's already known {KNOWN_PR2_FIGURES} and does not replace them.", "",
              "| moment | label | tick | base ms | new ms |", "|---|---|---|---|---|"]
    lines += [f"| {Path(e['moment']).parent.parent.name}/{Path(e['moment']).name} | {e['label']} | {e['tick']} | {1000 * e['base']:.1f} | {1000 * e['new']:.1f} |" for e in entries]
    return "\n".join(lines) + "\n"


def summarise_command(args: argparse.Namespace) -> int:
    rows = [json.loads(line) for line in Path(args.times).read_text(encoding="utf-8").splitlines()]
    Path(args.out).write_text(render_summary(summarise_rows(rows)), encoding="utf-8")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tick")
    t.add_argument("--tree", required=True)
    t.add_argument("--folder", required=True)
    t.add_argument("--moment", nargs="+", required=True)
    t.add_argument("--load-only", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("--base-tree", required=True)
    r.add_argument("--new-tree", required=True)
    r.add_argument("--folder", action="append", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--repeats", type=int, default=REPEATS)
    s = sub.add_parser("summarise")
    s.add_argument("--times", required=True)
    s.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    return {"tick": tick_command, "run": run_command, "summarise": summarise_command}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
