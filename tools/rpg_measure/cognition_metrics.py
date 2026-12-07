"""Goal-variety and cognition metrics of one saved replay (TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE).

    python -m tools.rpg_measure.cognition_metrics --replay <dir> --out <dir> [--state <canonical.json.gz>] [--label <name>]

Read-only; standard library only (nothing from ``src``). Writes ``cognition_metrics.json`` and ``cognition_metrics.md``.
Output has no timestamps and no absolute paths: the same input gives the same bytes.

Goal time: a body's goal lasts from one ``target_purpose_set`` to the next. A set whose project kind is the literal "none" is reported
as "none"; ticks from the body's first update to its first goal, and after a cleared goal, are "no goal set". A body's span ends at its
death or at the replay's last tick. Shares divide by the summed spans of all bodies. Beliefs, known facts and the within-kind spread of
attributes, aptitudes and personality come from the end state and show "not available" without ``--state``.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from tools.rpg_measure.replay_reader import ReplayError, iter_updates, kinds_from_state, load_state

NO_GOAL = "(no goal set)"
UNCLASSIFIED = "unclassified"
CLASSES_FILE = Path(__file__).with_name("goal_classes.json")
MIN_GROUP = 3  # bodies a kind needs before its spread is reported


@dataclass
class Body:
    first: int
    goals: List[Tuple[int, Optional[str]]] = field(default_factory=list)  # (tick, kind or None for a cleared goal)
    death: Optional[int] = None


def load_classes(path: Path = CLASSES_FILE) -> Dict[str, str]:
    """goal kind -> class, from the data file. Keys starting with '_' are notes."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {kind: cls for cls, kinds in raw.items() if not cls.startswith("_") for kind in kinds}


def classify(kind: str, classes: Dict[str, str]) -> str:
    """The class of one replay value: project:<value> first, then goal:<value>; a value in neither is unclassified. One value per tick, so a tick is counted once."""
    return classes.get(f"project:{kind}") or classes.get(f"goal:{kind}") or UNCLASSIFIED


def collect(replay: Path | str) -> Tuple[Dict[int, Body], Dict[str, Set[str]], int, int, Counter]:
    """One pass: per-body goal changes and death, directive ids by kind, and the replay's first and last tick."""
    bodies: Dict[int, Body] = {}
    directives: Dict[str, Set[str]] = defaultdict(set)
    records: Counter = Counter()
    first = last = 0
    seen = False
    for t, U in iter_updates(replay):
        if not seen:
            first, seen = t, True
        last = t
        for sid, u in (U.get("entity_updates") or {}).items():
            body = bodies.setdefault(int(sid), Body(first=t))
            nav = u.get("navigation") or {}
            if "target_purpose_set" in nav:
                tp = nav["target_purpose_set"]
                kind = tp.get("project_kind") if isinstance(tp, dict) else None
                body.goals.append((t, kind or None))
            if (u.get("combat") or {}).get("alive_set") is False and body.death is None:
                body.death = t
            for d in (u.get("strategic") or {}).get("directives_add_or_update") or []:
                kind = str(d.get("kind"))
                records[kind] += 1
                directives[kind].add(str(d.get("id", json.dumps(d, sort_keys=True))))
    if not seen:
        raise ReplayError("no entity updates in the replay")
    return bodies, dict(directives), first, last, records


def intervals(body: Body, run_end: int) -> List[Tuple[str, int]]:
    """[(goal kind or NO_GOAL, ticks)] covering the body's span, which ends at its death or the run end."""
    end = body.death if body.death is not None else run_end
    out: List[Tuple[str, int]] = []
    cursor, current = body.first, None
    for t, kind in sorted(body.goals, key=lambda g: g[0]):
        t = min(max(t, cursor), end)
        if t > cursor:
            out.append((current or NO_GOAL, t - cursor))
        cursor, current = t, kind
    if end > cursor:
        out.append((current or NO_GOAL, end - cursor))
    return out


def _spread(values: List[float]) -> Optional[float]:
    mean = statistics.fmean(values)
    return statistics.pstdev(values) / mean if mean else None


def _dist(rows: Dict[int, Counter]) -> Dict[int, Dict[str, float]]:
    return {i: {k: v / sum(c.values()) for k, v in c.items()} for i, c in rows.items() if sum(c.values())}


def _tv_from_mean(mixes: List[Dict[str, float]]) -> float:
    keys = sorted({k for m in mixes for k in m})
    mean = {k: statistics.fmean(m.get(k, 0.0) for m in mixes) for k in keys}
    return statistics.fmean(0.5 * sum(abs(m.get(k, 0.0) - mean[k]) for k in keys) for m in mixes)


def _alive(state: Dict[str, Any]) -> Dict[int, Dict[str, Any]]:
    return {int(i): e for i, e in state.get("entities", {}).items() if (e.get("combat") or {}).get("alive", True) and (e.get("lifecycle") or {}).get("active", True)}


def _count(x: Any) -> int:
    return len(x) if hasattr(x, "__len__") else 0


def _summary(vals: List[int]) -> Dict[str, Any]:
    if not vals:
        return {"bodies": 0}
    return {"bodies": len(vals), "mean": round(statistics.fmean(vals), 3), "median": statistics.median(vals), "max": max(vals), "zero": sum(1 for v in vals if not v)}


def state_metrics(state: Dict[str, Any]) -> Dict[str, Any]:
    """Beliefs and known facts per alive body, and the spread of attributes, aptitudes and personality within each kind."""
    alive = _alive(state)
    kinds = kinds_from_state(state)
    out: Dict[str, Any] = {"alive_bodies": len(alive)}
    out["beliefs_per_body"] = _summary([_count((e.get("strategic") or {}).get("beliefs")) for e in alive.values()])
    out["known_facts_per_body"] = _summary([_count(((e.get("self_model") or {}).get("knowledge") or {}).get("facts")) for e in alive.values()])
    by_kind: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for i, e in alive.items():
        by_kind[kinds.get(i, "?")].append(e)
    spread: Dict[str, Any] = {}
    for kind in sorted(by_kind):
        group = by_kind[kind]
        if len(group) < MIN_GROUP:
            continue
        row: Dict[str, Any] = {"bodies": len(group)}
        for name, getter in (("attributes", lambda e: e.get("attributes")), ("aptitudes", lambda e: e.get("aptitude")), ("personality", lambda e: (e.get("identity") or {}).get("personality"))):
            cvs = []
            for key in sorted({k for e in group for k in (getter(e) or {})}):
                vals = [float(getter(e)[key]) for e in group if isinstance(getter(e), dict) and isinstance(getter(e).get(key), (int, float))]
                cv = _spread(vals) if len(vals) >= MIN_GROUP else None
                if cv is not None:
                    cvs.append(cv)
            row[f"median_cv_{name}"] = round(statistics.median(cvs), 4) if cvs else None
        spread[kind] = row
    out["within_kind_spread"] = spread
    return out


def compute(replay: Path | str, state: Optional[Dict[str, Any]] = None, classes: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    classes = classes if classes is not None else load_classes()
    bodies, directives, first, last, records = collect(replay)
    kinds = kinds_from_state(state)
    ticks: Counter = Counter()
    per_body: Dict[int, Counter] = {}
    for i, b in bodies.items():
        c: Counter = Counter()
        for kind, n in intervals(b, last):
            c[kind] += n
        per_body[i] = c
        ticks.update(c)
    total = sum(ticks.values())
    share = lambda n: round(n / total, 4) if total else 0.0  # noqa: E731
    cls_ticks: Counter = Counter()
    for kind, n in ticks.items():
        cls_ticks["no goal set" if kind == NO_GOAL else "none (literal goal)" if kind == "none" else classify(kind, classes)] += n
    held = {i: {k for k in c if k not in (NO_GOAL, "none")} for i, c in per_body.items()}
    distinct = Counter(len(v) for v in held.values())
    mixes = _dist({i: Counter({k: n for k, n in c.items() if k != NO_GOAL}) for i, c in per_body.items()})
    by_kind: Dict[str, Any] = {}
    if kinds:
        groups: Dict[str, List[int]] = defaultdict(list)
        for i in bodies:
            groups[kinds.get(i, "(kind unknown)")].append(i)
        for k in sorted(groups):
            ids = groups[k]
            kt: Counter = Counter()
            for i in ids:
                kt.update(per_body[i])
            ktot = sum(kt.values())
            by_kind[k] = {"bodies": len(ids), "body_ticks": ktot, "single_goal_bodies": sum(1 for i in ids if len(held[i]) == 1),
                          "goal_mix_spread": round(_tv_from_mean([mixes[i] for i in ids if i in mixes]), 4) if len([i for i in ids if i in mixes]) >= MIN_GROUP else None,
                          "time_share": {g: round(n / ktot, 4) for g, n in sorted(kt.items(), key=lambda kv: (-kv[1], kv[0]))} if ktot else {}}
    return {
        "replay": {"first_tick": first, "last_tick": last, "bodies_updated": len(bodies), "deaths": sum(1 for b in bodies.values() if b.death is not None), "body_ticks": total},
        "goal_time_share": {k: share(n) for k, n in sorted(ticks.items(), key=lambda kv: (-kv[1], kv[0]))},
        "class_share": {k: share(n) for k, n in sorted(cls_ticks.items(), key=lambda kv: (-kv[1], kv[0]))},
        "unclassified_kinds": sorted(k for k in ticks if k not in (NO_GOAL, "none") and classify(k, classes) == UNCLASSIFIED),
        "distinct_goal_kinds_per_body": {str(k): v for k, v in sorted(distinct.items())},
        "bodies_with_one_goal_kind": distinct.get(1, 0),
        "bodies_with_no_goal_kind": distinct.get(0, 0),
        "directives": {k: {"unique_ids": len(v), "records": records[k]} for k, v in sorted(directives.items(), key=lambda kv: (-len(kv[1]), kv[0]))},
        "by_kind": by_kind if kinds else "not available (no --state)",
        "state": state_metrics(state) if state else "not available (no --state)",
        "classes_used": classes,
    }


def render_md(m: Dict[str, Any], label: str) -> str:
    r = m["replay"]
    pct = lambda x: f"{x * 100:.1f}%"  # noqa: E731
    lines = [f"# Cognition metrics: {label}", "", f"{r['bodies_updated']} bodies updated, ticks {r['first_tick']}-{r['last_tick']}, {r['deaths']} deaths, {r['body_ticks']} body-ticks.", "",
             "## Goal time share", "", "| goal | share |", "|---|---|"]
    lines += [f"| {k} | {pct(v)} |" for k, v in m["goal_time_share"].items()]
    lines += ["", "## Class share", "", "| class | share | holds |", "|---|---|---|"]
    held: Dict[str, List[str]] = defaultdict(list)
    for key, cls in sorted(m["classes_used"].items()):
        held[cls].append(key)
    holds = {k: ", ".join(held.get(k, [])) or "-" for k in m["class_share"]}
    lines += [f"| {k} | {pct(v)} | {holds[k]} |" for k, v in m["class_share"].items()]
    if m["unclassified_kinds"]:
        lines += ["", "Unclassified goal kinds: " + ", ".join(m["unclassified_kinds"])]
    lines += ["", "## Variety", "", f"- Bodies holding one goal kind: {m['bodies_with_one_goal_kind']}; holding none: {m['bodies_with_no_goal_kind']}.",
              "- Distinct goal kinds per body (kinds: bodies): " + ", ".join(f"{k}: {v}" for k, v in m["distinct_goal_kinds_per_body"].items()), "",
              "## Directives (unique ids; records in brackets)", ""]
    lines += [f"- {k}: {v['unique_ids']} [{v['records']}]" for k, v in m["directives"].items()] or ["- none"]
    for title, key in (("Per kind", "by_kind"), ("End state", "state")):
        lines += ["", f"## {title}", ""]
        lines += [m[key]] if isinstance(m[key], str) else ["```json", json.dumps(m[key], indent=1, sort_keys=True), "```"]
    return "\n".join(lines) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--replay", required=True, type=Path, help="directory of chunk_NNNN.json files")
    ap.add_argument("--out", required=True, type=Path, help="directory for the two report files (created)")
    ap.add_argument("--state", type=Path, help="the run's canonical state (<name>.canonical.json.gz)")
    ap.add_argument("--label", help="name shown in the report title (default: the replay directory name)")
    a = ap.parse_args(argv)
    try:
        metrics = compute(a.replay, load_state(a.state) if a.state else None)
    except ReplayError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "cognition_metrics.json").write_text(json.dumps(metrics, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (a.out / "cognition_metrics.md").write_text(render_md(metrics, a.label or a.replay.name), encoding="utf-8")
    print("cognition_metrics.json\ncognition_metrics.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
