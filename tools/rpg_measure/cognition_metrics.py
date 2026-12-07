"""Goal-variety and cognition metrics of one saved replay (TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE).

    python -m tools.rpg_measure.cognition_metrics --replay <dir> --out <dir> [--state <canonical.json.gz>] [--label <name>]

Read-only; standard library only (nothing from ``src``). Writes ``cognition_metrics.json`` and ``cognition_metrics.md``.
Output has no timestamps and no absolute paths: the same input gives the same bytes.

The replay writes every optional update field, so ``null`` means UNCHANGED, never cleared (``src/engine/patches.py``).
Goal time (primary) is the project a body HOLDS: ``strategic.current_project_id_set`` (a string takes that project, ``""`` clears it),
with the kind from ``projects_add_or_update``. Ticks before a body's first such write are "(not yet seen)".
Movement purpose (second table, not goal time) is the project kind recorded with the body's movement target: a new ``target_set``
replaces it, ``target_clear`` / ``clear_target`` clears it, a re-emitted same target keeps it.
A body's span runs from its first update to its death or the replay's last tick; shares divide by the summed spans of all bodies.
Beliefs, known facts and the within-kind spread come from the end state and show "not available" without ``--state``.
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

NO_GOAL = "(no current project)"
NOT_SEEN = "(not yet seen)"
UNKNOWN_KIND = "(unknown kind)"
TARGET_CLEARED = "(target cleared)"
NO_PURPOSE = "(none recorded)"
UNCLASSIFIED = "unclassified"
PARTY_CLASS = "social"  # rpg-designer: a follower holds its leader's objective kind as its project kind (party sync)
CLASSES_FILE = Path(__file__).with_name("goal_classes.json")
MIN_GROUP = 3  # bodies a kind needs before its spread is reported


@dataclass
class Body:
    first: int
    goals: List[Tuple[int, str]] = field(default_factory=list)  # (tick, held project kind or NO_GOAL)
    moves: List[Tuple[int, str]] = field(default_factory=list)  # (tick, movement purpose)
    projects: Dict[str, str] = field(default_factory=dict)  # project id -> kind
    current_ids: Set[str] = field(default_factory=set)  # ids that were ever the current project
    target: Any = None
    death: Optional[int] = None


def load_classes(path: Path = CLASSES_FILE) -> Dict[str, str]:
    """goal kind -> class, from the data file. Keys starting with '_' are notes."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {kind: cls for cls, kinds in raw.items() if not cls.startswith("_") for kind in kinds}


def load_party_follow(path: Path = CLASSES_FILE) -> Set[str]:
    """The ObjectiveKind strings that, held as a project kind, mean "party follow" (class ``PARTY_CLASS``)."""
    return set(json.loads(path.read_text(encoding="utf-8"))["_party_follow_objective_kinds"])


def classify(kind: str, classes: Dict[str, str], party: Optional[Set[str]] = None) -> str:
    """The class of one replay value: project:<value>, then goal:<value>, then a party-follow objective kind; else unclassified. One value per tick."""
    found = classes.get(f"project:{kind}") or classes.get(f"goal:{kind}")
    if found:
        return found
    return PARTY_CLASS if kind in (load_party_follow() if party is None else party) else UNCLASSIFIED


def _is_party_follow(kind: str, classes: Dict[str, str], party: Set[str]) -> bool:
    return kind in party and f"project:{kind}" not in classes and f"goal:{kind}" not in classes


def _read_update(body: Body, t: int, u: Dict[str, Any]) -> None:
    """Apply one body's update. A null field is unchanged."""
    strat = u.get("strategic") or {}
    for p in strat.get("projects_add_or_update") or []:
        body.projects[str(p.get("id"))] = str(p.get("kind"))
    pid = strat.get("current_project_id_set")
    if pid is not None:
        body.goals.append((t, NO_GOAL if pid == "" else body.projects.get(str(pid), UNKNOWN_KIND)))
        body.current_ids.add(str(pid))
    nav = u.get("navigation") or {}
    target, purpose = nav.get("target_set"), nav.get("target_purpose_set")
    if target is not None:
        if purpose is not None:
            body.moves.append((t, purpose.get("project_kind") or NO_PURPOSE))
        elif target != body.target:
            body.moves.append((t, NO_PURPOSE))
        body.target = target
    elif nav.get("target_clear") or nav.get("clear_target"):
        body.moves.append((t, TARGET_CLEARED))
        body.target = None
    if (u.get("combat") or {}).get("alive_set") is False and body.death is None:
        body.death = t


def collect(replay: Path | str) -> Tuple[Dict[int, Body], Dict[str, Set[str]], int, int, Counter]:
    """One pass: per-body held project and movement purpose changes and death, directive ids by kind, and the first and last tick."""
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
            _read_update(bodies.setdefault(int(sid), Body(first=t)), t, u)
            for d in (u.get("strategic") or {}).get("directives_add_or_update") or []:
                kind = str(d.get("kind"))
                records[kind] += 1
                directives[kind].add(str(d.get("id", json.dumps(d, sort_keys=True))))
    if not seen:
        raise ReplayError("no entity updates in the replay")
    return bodies, dict(directives), first, last, records


def intervals(body: Body, changes: List[Tuple[int, str]], initial: str, run_end: int) -> List[Tuple[str, int]]:
    """[(value, ticks)] covering the body's span, which ends at its death or the run end."""
    end = body.death if body.death is not None else run_end
    out: List[Tuple[str, int]] = []
    cursor, current = body.first, initial
    for t, value in changes:
        t = min(max(t, cursor), end)
        if t > cursor:
            out.append((current, t - cursor))
        cursor, current = t, value
    if end > cursor:
        out.append((current, end - cursor))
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


def project_use(bodies: Dict[int, Body]) -> Dict[str, Dict[str, Any]]:
    """Per kind: project ids written in the replay, and how many of them were ever their body's current project."""
    created: Counter = Counter()
    used: Counter = Counter()
    for b in bodies.values():
        for pid, kind in b.projects.items():
            created[kind] += 1
            used[kind] += pid in b.current_ids
    return {k: {"created": n, "ever_current": used[k], "never_current_share": round(1 - used[k] / n, 4)}
            for k, n in sorted(created.items(), key=lambda kv: (-kv[1], kv[0]))}


def compute(replay: Path | str, state: Optional[Dict[str, Any]] = None, classes: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    classes = classes if classes is not None else load_classes()
    party = load_party_follow()
    bodies, directives, first, last, records = collect(replay)
    kinds = kinds_from_state(state)
    ticks: Counter = Counter()
    per_body: Dict[int, Counter] = {}
    for i, b in bodies.items():
        c: Counter = Counter()
        for kind, n in intervals(b, b.goals, NOT_SEEN, last):
            c[kind] += n
        per_body[i] = c
        ticks.update(c)
    total = sum(ticks.values())
    share = lambda n: round(n / total, 4) if total else 0.0  # noqa: E731
    move: Counter = Counter()
    for b in bodies.values():
        for value, n in intervals(b, b.moves, NO_PURPOSE, last):
            move[value] += n
    cls_ticks: Counter = Counter()
    for kind, n in ticks.items():
        cls_ticks["no current project" if kind == NO_GOAL else "not yet seen" if kind == NOT_SEEN else classify(kind, classes, party)] += n
    held = {i: {k for k in c if k not in (NO_GOAL, NOT_SEEN)} for i, c in per_body.items()}
    distinct = Counter(len(v) for v in held.values())
    mixes = _dist({i: Counter({k: n for k, n in c.items() if k not in (NO_GOAL, NOT_SEEN)}) for i, c in per_body.items()})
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
        "movement_purpose_share": {k: share(n) for k, n in sorted(move.items(), key=lambda kv: (-kv[1], kv[0]))},
        "kinds_without_project_key": sorted(k for k in ticks if k not in (NO_GOAL, NOT_SEEN) and f"project:{k}" not in classes),
        "party_follow_share": {k: share(n) for k, n in sorted(ticks.items()) if _is_party_follow(k, classes, party)},
        "project_use": project_use(bodies),
        "unclassified_kinds": sorted(k for k in ticks if k not in (NO_GOAL, NOT_SEEN) and classify(k, classes, party) == UNCLASSIFIED),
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
             "## Goal time share (the project a body holds)", "", "| goal | share |", "|---|---|"]
    lines += [f"| {k} | {pct(v)} |" for k, v in m["goal_time_share"].items()]
    lines += ["", "## Class share (held project)", "", "| class | share | holds |", "|---|---|---|"]
    shares = {**m["class_share"], **{k: m["class_share"].get(k, 0.0) for k in sorted(set(m["classes_used"].values()) | {UNCLASSIFIED})}}
    held: Dict[str, List[str]] = defaultdict(list)
    for key, cls in sorted(m["classes_used"].items()):
        held[cls].append(key)
    holds = {k: ", ".join(held.get(k, [])) or "-" for k in shares}
    follow = m["party_follow_share"]
    for k, v in shares.items():
        lines.append(f"| {k} | {pct(v)} | {holds[k]} |")
        if k == PARTY_CLASS:
            lines.append(f"| {k}: party follow (part of the row above) | {pct(sum(follow.values()))} | {', '.join(follow) or '-'} |")
    if follow:
        lines += ["", "Party sync writes an objective kind into ProjectState.kind, so a follower's held project hides the leader's motive."]
    if m["unclassified_kinds"]:
        lines += ["", "Unclassified goal kinds: " + ", ".join(m["unclassified_kinds"])]
    if m["kinds_without_project_key"]:
        lines += ["", "Held projects carry kind strings that are not ProjectKind values (no project: key in the classes table): " + ", ".join(m["kinds_without_project_key"]) + "."]
    lines += ["", "## Projects created by kind vs ever held as current", "",
              "A project id written for a body, and whether it was ever that body's current project.", "",
              "| kind | created | ever current | never current |", "|---|---|---|---|"]
    lines += [f"| {k} | {v['created']} | {v['ever_current']} | {pct(v['never_current_share'])} |" for k, v in m["project_use"].items()]
    lines += ["", "## Movement purpose share (not goal time)", "",
              "The project kind recorded with a body's movement target. The cognition brief section 2 numbers measured this, not goal time.", "",
              "| purpose | share |", "|---|---|"]
    lines += [f"| {k} | {pct(v)} |" for k, v in m["movement_purpose_share"].items()]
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
