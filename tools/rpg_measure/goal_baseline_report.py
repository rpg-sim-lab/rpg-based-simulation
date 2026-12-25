"""Read a goal-baseline run folder (``goal_baseline_run.py run``): goals and scores per kind, how often bodies think, and one-page life stories. Standard library only.

    python3 tools/rpg_measure/goal_baseline_report.py goals --run <folder> --out goals.md
    python3 tools/rpg_measure/goal_baseline_report.py lives --run <folder> --out <folder> [--bodies 3,7]

"Best" is the highest ``utility`` among a pass's listed candidates (the trace lists those above zero). The winner is the top of the competition, not
necessarily the adopted project (docs/observability/goal_choice_trace_contract.md); the goal a body held is read from the timeline.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

THRESHOLDS = (25.0, 50.0)
TOWN_WORK = ("worker", "merchant", "blacksmith")
FIGHTING_WORK = ("guard", "scout", "hero")
NOT_TOWN = ("goblin", "bandit", "orc", "raider")  # their scouts and guards are not town bodies
STORY_ROWS = 25
TRACE_FILE = "goal_choice_trace.jsonl"  # the run's copy in its out folder


def kind_label(body: Dict[str, Any]) -> str:
    occupation = body.get("occupation")
    return body["kind"] if not occupation or occupation == body["kind"] else f"{body['kind']}/{occupation}"


def quantiles(values: Sequence[float]) -> str:
    """n, p10, median, mean, p90."""
    if not values:
        return "n=0"
    ordered = sorted(values)
    at = lambda q: ordered[round(q * (len(ordered) - 1))]  # noqa: E731
    return f"n={len(ordered)} p10={at(0.1):.1f} median={statistics.median(ordered):.1f} mean={statistics.fmean(ordered):.1f} p90={at(0.9):.1f}"


def _share(part: int, whole: int) -> str:
    return "n/a" if not whole else f"{part / whole:.1%} ({part}/{whole})"


class KindGoals:
    def __init__(self) -> None:
        self.passes = 0
        self.no_candidate = 0
        self.single = 0
        self.winners: Dict[str, List[float]] = defaultdict(list)
        self.no_winner = 0
        self.gaps: List[float] = []
        self.runners: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))  # winner -> runner-up -> its scores
        self.best_by_body: Dict[int, List[float]] = defaultdict(list)

    def add(self, row: Dict[str, Any]) -> None:
        self.passes += 1
        winner = row["winner"]
        if winner is None:
            self.no_winner += 1
        else:
            self.winners[winner["kind"]].append(winner["utility"])
            # Candidates are in rank order: the first one that is not the winner. It can outrank the winner (no target).
            second = next((c for c in row["candidates"] if c != winner), None)
            if second is not None:
                self.runners[winner["kind"]][second["kind"]].append(second["utility"])
        scores = sorted((c["utility"] for c in row["candidates"]), reverse=True)
        if not scores:
            self.no_candidate += 1
            return
        self.best_by_body[row["entity_id"]].append(scores[0])
        if len(scores) == 1:
            self.single += 1
        else:
            self.gaps.append(scores[0] - scores[1])

    def under(self, threshold: float) -> Dict[str, str]:
        """Passes, and bodies three ways: any pass under, the median pass under, every pass under. Passes with no candidate are not counted."""
        bests = [b for series in self.best_by_body.values() for b in series]
        bodies = len(self.best_by_body)
        return {
            "passes": _share(sum(b < threshold for b in bests), len(bests)),
            "bodies_ever": _share(sum(min(s) < threshold for s in self.best_by_body.values()), bodies),
            "bodies_median": _share(sum(statistics.median(s) < threshold for s in self.best_by_body.values()), bodies),
            "bodies_always": _share(sum(max(s) < threshold for s in self.best_by_body.values()), bodies),
        }


def collect_goals(rows: Iterable[Dict[str, Any]], bodies: Dict[str, Dict[str, Any]]) -> Dict[str, KindGoals]:
    by_kind: Dict[str, KindGoals] = defaultdict(KindGoals)
    for row in rows:
        body = bodies.get(str(row["entity_id"]))
        by_kind["unknown" if body is None else kind_label(body)].add(row)
    return dict(by_kind)


def think_rates(passes: Dict[str, Dict[str, List[int]]], bodies: Dict[str, Dict[str, Any]], trace_rows: Dict[str, int]) -> Dict[str, Dict[str, float]]:
    """Per kind: living body-ticks, the three counts, and evaluate calls that wrote no trace row."""
    out: Dict[str, Dict[str, float]] = defaultdict(lambda: {"bodies": 0, "alive_ticks": 0, "expiry_passes": 0, "evaluate_calls": 0, "decide_calls": 0, "trace_rows": 0})
    for body_id, body in bodies.items():
        row = out[kind_label(body)]
        row["bodies"] += 1
        row["alive_ticks"] += body["alive_ticks"]
        row["trace_rows"] += trace_rows.get(body_id, 0)
        for expiry, evaluate, decide in passes.get(body_id, {}).values():
            row["expiry_passes"] += expiry
            row["evaluate_calls"] += evaluate
            row["decide_calls"] += decide
    return dict(out)


def render_goals(run: Dict[str, Any], goals: Dict[str, KindGoals], rates: Dict[str, Dict[str, float]]) -> str:
    lines = [f"# Goal baseline: {run['world']} seed {run['seed']}, {run['ticks']} ticks, {run['sha'][:9]}"]
    dropped = run["trace_summary"]["records_dropped"]
    lines.append(f"Trace rows written {run['trace_summary']['records_written']}, dropped {dropped}{' (THE TRACE IS INCOMPLETE)' if dropped else ''}."
                 f" Same final hash with trace and counters off: {run.get('hash_equal', 'not checked')}.")
    for kind in sorted(goals):
        g = goals[kind]
        lines += ["", f"## {kind}", f"Goal competitions: {g.passes}. No candidate above zero (own row, not counted as under a threshold): {_share(g.no_candidate, g.passes)}."
                  f" No winner: {_share(g.no_winner, g.passes)}."]
        lines += ["", "| winner | passes | winning score |", "|---|---|---|"]
        lines += [f"| {name} | {len(s)} | {quantiles(s)} |" for name, s in sorted(g.winners.items(), key=lambda kv: -len(kv[1]))]
        lines += ["", "| best candidate under | passes | bodies: any pass | bodies: median pass | bodies: every pass |", "|---|---|---|---|---|"]
        for threshold in THRESHOLDS:
            u = g.under(threshold)
            lines.append(f"| {threshold:.0f} | {u['passes']} | {u['bodies_ever']} | {u['bodies_median']} | {u['bodies_always']} |")
        lines.append(f"\nGap best to second: {quantiles(g.gaps)}; passes with one candidate only: {g.single}.")
    lines += ["", "## How often bodies think (counts, not cost)", "",
              "| kind | bodies | living body-ticks | expiry-entry passes | evaluate calls | without a trace row | decide() calls | evaluate per 100 living ticks |",
              "|---|---|---|---|---|---|---|---|"]
    for kind, r in sorted(rates.items()):
        per = 100 * r["evaluate_calls"] / r["alive_ticks"] if r["alive_ticks"] else 0.0
        decide = r["decide_calls"] if run.get("has_decide") else "no decide() on this tree"
        lines.append(f"| {kind} | {r['bodies']:.0f} | {r['alive_ticks']:.0f} | {r['expiry_passes']:.0f} | {r['evaluate_calls']:.0f} |"
                     f" {r['evaluate_calls'] - r['trace_rows']:.0f} | {decide} | {per:.2f} |")
    return "\n".join(lines) + "\n"


def render_runners(goals: Dict[str, KindGoals]) -> str:
    """Per body kind and winning goal: which goal came next (highest listed candidate other than the winner), how often and at what score."""
    lines = ["", "## Runner-up goals"]
    for kind in sorted(goals):
        g = goals[kind]
        lines += ["", f"### {kind}", "", "| winner | runner-up | share of the winner's passes | runner-up score |", "|---|---|---|---|"]
        for name, won in sorted(g.winners.items(), key=lambda kv: -len(kv[1])):
            runners = g.runners.get(name, {})
            lines += [f"| {name} | {second} | {_share(len(s), len(won))} | {quantiles(s)} |" for second, s in sorted(runners.items(), key=lambda kv: -len(kv[1]))]
            alone = len(won) - sum(len(s) for s in runners.values())
            if alone:
                lines.append(f"| {name} | none above zero | {_share(alone, len(won))} | n=0 |")
    return "\n".join(lines) + "\n"


def render_blockers(wins: Sequence[Dict[str, Any]], bodies: Dict[str, Dict[str, Any]]) -> str:
    by_kind: Dict[str, Counter] = defaultdict(Counter)
    for win in wins:
        body = bodies.get(str(win["id"]))
        by_kind["unknown" if body is None else kind_label(body)][(win["blocker_kind"], win["subject"], win["project"])] += 1
    lines = ["", "## What resolve_blocker won for"]
    for kind, counts in sorted(by_kind.items()):
        lines += ["", f"### {kind}", "", "| blocker kind | subject | project held | passes |", "|---|---|---|---|"]
        lines += [f"| {blocker} | {subject} | {project or 'none'} | {n} |" for (blocker, subject, project), n in counts.most_common()]
    return "\n".join(lines) + "\n"


def render_shared_tiles(moments: Dict[str, List[Dict[str, Any]]]) -> str:
    lines = ["", "## Tiles shared by two or more objects, per saved moment"]
    for tick, tiles in sorted(moments.items(), key=lambda kv: int(kv[0])):
        held = "; ".join(f"{tuple(t['tile'])}: " + ", ".join(f"{kind} {i}" for kind, i in t["occupants"]) for t in tiles)
        lines.append(f"- tick {tick}: {held or 'none'}")
    return "\n".join(lines) + "\n"


def _category(body: Dict[str, Any]) -> Optional[str]:
    text = " ".join(str(body.get(k) or "") for k in ("kind", "occupation", "archetype_id")).lower()
    if "plant_eater" in text or "grazer" in text:
        return "grazer"
    if "wolf" in text:
        return "wolf"
    if any(word in text for word in NOT_TOWN):
        return None
    if any(word in text for word in FIGHTING_WORK):
        return "fighter"
    return "townsperson" if any(word in text for word in TOWN_WORK) else None


def choose_bodies(bodies: Dict[str, Dict[str, Any]], trace_rows: Dict[str, int]) -> Dict[str, str]:
    """category -> the body of it with the most goal competitions (ties: lower id)."""
    chosen: Dict[str, str] = {}
    for body_id in sorted(bodies, key=lambda i: (-trace_rows.get(i, 0), int(i))):
        category = _category(bodies[body_id])
        if category is not None:
            chosen.setdefault(category, body_id)
    return chosen


def _merged_hurts(rows: Sequence[Dict[str, Any]], window: int = 50) -> List[str]:
    spells: List[List[Any]] = []  # first tick, last tick, damage, hp, attacker
    for r in rows:
        if spells and r["tick"] - spells[-1][1] <= window and spells[-1][4] == r["by"]:
            spells[-1][1], spells[-1][3] = r["tick"], r["hp"]
            spells[-1][2] += r["damage"]
        else:
            spells.append([r["tick"], r["tick"], r["damage"], r["hp"], r["by"]])
    return [f"tick {a}-{b}: lost {d} hp (down to {hp}), last attacker {by}" for a, b, d, hp, by in spells]


def _capped(lines: Sequence[str], cap: int = STORY_ROWS) -> List[str]:
    if len(lines) <= cap:
        return list(lines)
    return list(lines[: cap // 2]) + [f"... {len(lines) - cap} more ..."] + list(lines[-(cap - cap // 2):])


def life_story(title: str, body: Dict[str, Any], events: Sequence[Dict[str, Any]], choices: Counter, scores: Dict[str, List[float]]) -> str:
    of = lambda kind: [e for e in events if e["type"] == kind]  # noqa: E731
    places = of("place")
    step = max(1, len(places) // STORY_ROWS)
    deaths = [f"tick {d['tick']}: died ({d['cause']}, last attacker {d['by']}) at {d['pos']}" for d in of("died")]
    lines = [f"# {title}: body {body['id']}, {kind_label(body)}", "",
             f"Seen from tick {body['first_tick']}; living ticks {body['alive_ticks']}; removed at {body['removed_tick']}.", "", "## What it chose"]
    lines += [f"- {kind}: won {n} times, mean score {statistics.fmean(scores[kind]):.1f}" for kind, n in choices.most_common(8)] or ["- no goal competition recorded"]
    lines += ["", "Goal held over time:"] + _capped([f"- tick {g['tick']}: {g['goal'] or 'none'}" for g in of("goal")])
    lines += ["", "## Where it went"] + _capped([f"- tick {p['tick']}: {p['region']} {p['pos']}" for p in places[::step]])
    lines += ["", "## What happened", f"- ate {len(of('ate'))} times, began to rest {len(of('rest'))} times"]
    lines += _capped([f"- {s}" for s in _merged_hurts(of("hurt"))]) + [f"- {d}" for d in deaths]
    return "\n".join(lines) + "\n"


def _read_jsonl(path: Path) -> Iterable[Dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def _load(run_dir: Path) -> tuple[Dict[str, Any], Dict[str, Dict[str, Any]]]:
    return tuple(json.loads((run_dir / name).read_text(encoding="utf-8")) for name in ("run.json", "bodies.json"))  # type: ignore[return-value]


def goals_command(args: argparse.Namespace) -> int:
    run_dir = Path(args.run)
    run, bodies = _load(run_dir)
    rows_by_body: Counter = Counter()

    def rows() -> Iterable[Dict[str, Any]]:
        for row in _read_jsonl(run_dir / TRACE_FILE):
            rows_by_body[str(row["entity_id"])] += 1
            yield row

    goals = collect_goals(rows(), bodies)
    passes = json.loads((run_dir / "passes.json").read_text(encoding="utf-8"))
    wins, tiles = (json.loads((run_dir / name).read_text(encoding="utf-8")) for name in ("blocker_wins.json", "shared_tiles.json"))
    text = render_goals(run, goals, think_rates(passes, bodies, rows_by_body)) + render_runners(goals) + render_blockers(wins, bodies) + render_shared_tiles(tiles)
    Path(args.out).write_text(text, encoding="utf-8")
    return 0


def lives_command(args: argparse.Namespace) -> int:
    run_dir, out = Path(args.run), Path(args.out)
    run, bodies = _load(run_dir)
    choices: Dict[str, Counter] = defaultdict(Counter)
    scores: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    rows_by_body: Counter = Counter()
    for row in _read_jsonl(run_dir / TRACE_FILE):
        body_id = str(row["entity_id"])
        rows_by_body[body_id] += 1
        if row["winner"] is not None:
            choices[body_id][row["winner"]["kind"]] += 1
            scores[body_id][row["winner"]["kind"]].append(row["winner"]["utility"])
    chosen = {f"body_{i}": i for i in args.bodies.split(",")} if args.bodies else choose_bodies(bodies, rows_by_body)
    events: Dict[str, List[Dict[str, Any]]] = {i: [] for i in chosen.values()}
    for event in _read_jsonl(run_dir / "timeline.jsonl"):
        if str(event["id"]) in events:
            events[str(event["id"])].append(event)
    out.mkdir(parents=True, exist_ok=True)
    for title, body_id in chosen.items():
        story = life_story(f"{title} in {run['world']}", bodies[body_id], events[body_id], choices[body_id], scores[body_id])
        (out / f"life_{run['world']}_{title}.md").write_text(story, encoding="utf-8")
    print(json.dumps({"world": run["world"], "chosen": chosen}))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("goals", "lives"):
        p = sub.add_parser(name)
        p.add_argument("--run", required=True)
        p.add_argument("--out", required=True)
        if name == "lives":
            p.add_argument("--bodies")
    args = parser.parse_args(argv)
    return goals_command(args) if args.cmd == "goals" else lives_command(args)


if __name__ == "__main__":
    sys.exit(main())
