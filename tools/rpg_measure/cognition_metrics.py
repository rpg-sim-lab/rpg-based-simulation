"""Goal-variety and cognition metrics of one saved replay (TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE).

    python -m tools.rpg_measure.cognition_metrics --replay <dir> --out <dir> [--state <canonical.json.gz>] [--reflex-trace <reflex_trace.jsonl>] [--label <name>]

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

from tools.rpg_measure.replay_reader import (
    ReplayError,
    iter_updates,
    kinds_from_state,
    load_state,
)

NO_GOAL = "(no current project)"
NOT_SEEN = "(not yet seen)"
NOT_GOALS = (NO_GOAL, NOT_SEEN)  # tick values that are not a goal kind
UNKNOWN_KIND = "(unknown kind)"
TARGET_CLEARED = "(target cleared)"
NO_PURPOSE = "(none recorded)"
UNCLASSIFIED = "unclassified"
REFLEX_NOT_MEASURED = "not measured (no --reflex-trace; OBS_REFLEX_TRACE is off by default)"
REFLEX_NO_SHARE = "no share: neither the reflex trace nor the replay counts every action taken, so there is no honest denominator"
PARTY_CLASS = "social"  # rpg-designer: a follower holds its leader's objective kind as its project kind (party sync)
CLASSES_FILE = Path(__file__).with_name("goal_classes.json")
MIN_GROUP = 3  # bodies a kind needs before its spread is reported


@dataclass
class Body:
    """What one pass keeps of one body: its held-project and movement-purpose changes, its projects and its death."""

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


def _read_goal(body: Body, t: int, strat: Dict[str, Any]) -> None:
    for p in strat.get("projects_add_or_update") or []:
        body.projects[str(p.get("id"))] = str(p.get("kind"))
    pid = strat.get("current_project_id_set")
    if pid is not None:
        body.goals.append((t, NO_GOAL if pid == "" else body.projects.get(str(pid), UNKNOWN_KIND)))
        body.current_ids.add(str(pid))


def _read_movement(body: Body, t: int, nav: Dict[str, Any]) -> None:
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


def _read_update(body: Body, t: int, u: Dict[str, Any]) -> None:
    """Apply one body's update. A null field is unchanged."""
    _read_goal(body, t, u.get("strategic") or {})
    _read_movement(body, t, u.get("navigation") or {})
    if (u.get("combat") or {}).get("alive_set") is False and body.death is None:
        body.death = t


def collect(replay: Path | str) -> Tuple[Dict[int, Body], Dict[str, Set[str]], int, int, Counter]:
    """One pass: per-body held project and movement purpose changes and death, directive ids by kind, and the first and last tick."""
    bodies: Dict[int, Body] = {}
    directives: Dict[str, Set[str]] = defaultdict(set)
    records: Counter = Counter()
    first = last = 0
    seen = False
    for t, update in iter_updates(replay):
        if not seen:
            first, seen = t, True
        last = t
        for sid, u in (update.get("entity_updates") or {}).items():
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


def _section(entity: Dict[str, Any], name: str) -> Dict[str, Any]:
    """One keyed block of an entity ("attributes", "aptitude" or "personality"); empty when it is not a mapping."""
    found = (entity.get("identity") or {}).get(name) if name == "personality" else entity.get(name)
    return found if isinstance(found, dict) else {}


def _median_cv(group: List[Dict[str, Any]], name: str) -> Optional[float]:
    sections = [_section(e, name) for e in group]
    cvs = []
    for key in sorted({k for s in sections for k in s}):
        vals = [float(s[key]) for s in sections if isinstance(s.get(key), (int, float))]
        cv = _spread(vals) if len(vals) >= MIN_GROUP else None
        if cv is not None:
            cvs.append(cv)
    return round(statistics.median(cvs), 4) if cvs else None


def _within_kind_spread(alive: Dict[int, Dict[str, Any]], kinds: Dict[int, str]) -> Dict[str, Any]:
    by_kind: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for i, e in alive.items():
        by_kind[kinds.get(i, "?")].append(e)
    spread: Dict[str, Any] = {}
    for kind in sorted(by_kind):
        group = by_kind[kind]
        if len(group) < MIN_GROUP:
            continue
        row: Dict[str, Any] = {"bodies": len(group)}
        for label, name in (("attributes", "attributes"), ("aptitudes", "aptitude"), ("personality", "personality")):
            row[f"median_cv_{label}"] = _median_cv(group, name)
        spread[kind] = row
    return spread


def state_metrics(state: Dict[str, Any]) -> Dict[str, Any]:
    """Beliefs and known facts per alive body, and the spread of attributes, aptitudes and personality within each kind."""
    alive = _alive(state)
    out: Dict[str, Any] = {"alive_bodies": len(alive)}
    out["beliefs_per_body"] = _summary([_count((e.get("strategic") or {}).get("beliefs")) for e in alive.values()])
    out["known_facts_per_body"] = _summary([_count(((e.get("self_model") or {}).get("knowledge") or {}).get("facts")) for e in alive.values()])
    out["within_kind_spread"] = _within_kind_spread(alive, kinds_from_state(state))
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


def _ranked(counts: Counter) -> List[Tuple[str, int]]:
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def _shares(counts: Counter, total: int) -> Dict[str, float]:
    return {k: round(n / total, 4) if total else 0.0 for k, n in _ranked(counts)}


def _summed_ticks(spans: List[List[Tuple[str, int]]]) -> Counter:
    out: Counter = Counter()
    for span in spans:
        for value, n in span:
            out[value] += n
    return out


def _class_ticks(ticks: Counter, classes: Dict[str, str], party: Set[str]) -> Counter:
    named = {NO_GOAL: "no current project", NOT_SEEN: "not yet seen"}
    out: Counter = Counter()
    for kind, n in ticks.items():
        out[named.get(kind) or classify(kind, classes, party)] += n
    return out


def _goal_ticks(counts: Counter) -> Counter:
    return Counter({k: n for k, n in counts.items() if k not in NOT_GOALS})


def _kind_row(ids: List[int], per_body: Dict[int, Counter]) -> Dict[str, Any]:
    total: Counter = Counter()
    for i in ids:
        total.update(per_body[i])
    all_ticks = sum(total.values())
    mixes = _dist({i: _goal_ticks(per_body[i]) for i in ids})
    spread = round(_tv_from_mean(list(mixes.values())), 4) if len(mixes) >= MIN_GROUP else None
    return {"bodies": len(ids), "body_ticks": all_ticks, "single_goal_bodies": sum(1 for i in ids if len(_goal_ticks(per_body[i])) == 1),
            "goal_mix_spread": spread,
            "time_share": {g: round(n / all_ticks, 4) for g, n in _ranked(total)} if all_ticks else {}}


def _by_kind(kinds: Dict[int, str], per_body: Dict[int, Counter]) -> Dict[str, Any]:
    groups: Dict[str, List[int]] = defaultdict(list)
    for i in per_body:
        groups[kinds.get(i, "(kind unknown)")].append(i)
    return {k: _kind_row(groups[k], per_body) for k in sorted(groups)}


def reflex_counts(trace: Path) -> Dict[str, Any]:
    """Firings by reflex id from one ``reflex_trace.jsonl``; ``records_dropped`` comes from the summary file beside it ("unknown" without one).
    The writer creates the trace file on the first record only, so a missing file beside a summary with ``records_written`` 0 is a measured zero."""
    counts: Counter = Counter()
    summary = trace.with_name("reflex_trace_summary.json")
    try:
        told = json.loads(summary.read_text(encoding="utf-8")) if summary.exists() else {}
        dropped = told["records_dropped"] if told else "unknown"
        if trace.exists() or told.get("records_written") != 0:
            with trace.open(encoding="utf-8") as fh:
                counts.update(str(json.loads(line)["reflex"]) for line in fh if line.strip())
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ReplayError(f"unreadable reflex trace {trace.name}: {exc!r}") from exc
    return {"records": sum(counts.values()), "by_reflex": dict(_ranked(counts)), "records_dropped": dropped, "share": REFLEX_NO_SHARE}


def compute(replay: Path | str, state: Optional[Dict[str, Any]] = None, classes: Optional[Dict[str, str]] = None, reflex_trace: Optional[Path] = None) -> Dict[str, Any]:
    """Every metric of one replay, as the mapping ``cognition_metrics.json`` holds."""
    classes = classes if classes is not None else load_classes()
    party = load_party_follow()
    bodies, directives, first, last, records = collect(replay)
    kinds = kinds_from_state(state)
    per_body = {i: _summed_ticks([intervals(b, b.goals, NOT_SEEN, last)]) for i, b in bodies.items()}
    ticks = _summed_ticks([list(c.items()) for c in per_body.values()])
    total = sum(ticks.values())
    move = _summed_ticks([intervals(b, b.moves, NO_PURPOSE, last) for b in bodies.values()])
    goal_names = sorted(_goal_ticks(ticks))
    distinct = Counter(len(_goal_ticks(c)) for c in per_body.values())
    return {
        "replay": {"first_tick": first, "last_tick": last, "bodies_updated": len(bodies), "deaths": sum(1 for b in bodies.values() if b.death is not None), "body_ticks": total},
        "goal_time_share": _shares(ticks, total),
        "class_share": _shares(_class_ticks(ticks, classes, party), total),
        "movement_purpose_share": _shares(move, total),
        "kinds_without_project_key": [k for k in goal_names if f"project:{k}" not in classes],
        "party_follow_share": {k: round(ticks[k] / total, 4) if total else 0.0 for k in sorted(ticks) if _is_party_follow(k, classes, party)},
        "project_use": project_use(bodies),
        "unclassified_kinds": [k for k in goal_names if classify(k, classes, party) == UNCLASSIFIED],
        "distinct_goal_kinds_per_body": {str(k): v for k, v in sorted(distinct.items())},
        "bodies_with_one_goal_kind": distinct.get(1, 0),
        "bodies_with_no_goal_kind": distinct.get(0, 0),
        "directives": {k: {"unique_ids": len(v), "records": records[k]} for k, v in sorted(directives.items(), key=lambda kv: (-len(kv[1]), kv[0]))},
        "by_kind": _by_kind(kinds, per_body) if kinds else "not available (no --state)",
        "state": state_metrics(state) if state else "not available (no --state)",
        "reflexes": reflex_counts(reflex_trace) if reflex_trace else REFLEX_NOT_MEASURED,
        "classes_used": classes,
    }


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def _class_table(m: Dict[str, Any]) -> List[str]:
    lines = ["", "## Class share (held project)", "", "| class | share | holds |", "|---|---|---|"]
    shares = {**m["class_share"], **{k: m["class_share"].get(k, 0.0) for k in sorted(set(m["classes_used"].values()) | {UNCLASSIFIED})}}
    held: Dict[str, List[str]] = defaultdict(list)
    for key, cls in sorted(m["classes_used"].items()):
        held[cls].append(key)
    follow = m["party_follow_share"]
    for k, v in shares.items():
        lines.append(f"| {k} | {_pct(v)} | {', '.join(held.get(k, [])) or '-'} |")
        if k == PARTY_CLASS:
            lines.append(f"| {k}: party follow (part of the row above) | {_pct(sum(follow.values()))} | {', '.join(follow) or '-'} |")
    return lines


def _class_notes(m: Dict[str, Any]) -> List[str]:
    lines: List[str] = []
    if m["party_follow_share"]:
        lines += ["", "Party sync writes an objective kind into ProjectState.kind, so a follower's held project hides the leader's motive."]
    if m["unclassified_kinds"]:
        lines += ["", "Unclassified goal kinds: " + ", ".join(m["unclassified_kinds"])]
    if m["kinds_without_project_key"]:
        lines += ["", "Held projects carry kind strings that are not ProjectKind values (no project: key in the classes table): " + ", ".join(m["kinds_without_project_key"]) + "."]
    return lines


def _use_and_movement(m: Dict[str, Any]) -> List[str]:
    lines = ["", "## Projects created by kind vs ever held as current", "",
             "A project id written for a body, and whether it was ever that body's current project.", "",
             "| kind | created | ever current | never current |", "|---|---|---|---|"]
    lines += [f"| {k} | {v['created']} | {v['ever_current']} | {_pct(v['never_current_share'])} |" for k, v in m["project_use"].items()]
    lines += ["", "## Movement purpose share (not goal time)", "",
              "The project kind recorded with a body's movement target. The cognition brief section 2 numbers measured this, not goal time.", "",
              "| purpose | share |", "|---|---|"]
    return lines + [f"| {k} | {_pct(v)} |" for k, v in m["movement_purpose_share"].items()]


def _variety_and_directives(m: Dict[str, Any]) -> List[str]:
    lines = ["", "## Variety", "", f"- Bodies holding one goal kind: {m['bodies_with_one_goal_kind']}; holding none: {m['bodies_with_no_goal_kind']}.",
             "- Distinct goal kinds per body (kinds: bodies): " + ", ".join(f"{k}: {v}" for k, v in m["distinct_goal_kinds_per_body"].items()), "",
             "## Directives (unique ids; records in brackets)", ""]
    return lines + ([f"- {k}: {v['unique_ids']} [{v['records']}]" for k, v in m["directives"].items()] or ["- none"])


def _reflexes(m: Dict[str, Any]) -> List[str]:
    r = m["reflexes"]
    head = ["", "## Reflex firings (actions set outside goal scoring)", ""]
    if isinstance(r, str):
        return head + [r]
    head += [f"{r['records']} records, {r['records_dropped']} dropped; {r['share']}.", "", "| reflex | firings |", "|---|---|"]
    return head + [f"| {k} | {v} |" for k, v in r["by_reflex"].items()]


def render_md(m: Dict[str, Any], label: str) -> str:
    """The same metrics as markdown tables, ``cognition_metrics.md``."""
    r = m["replay"]
    lines = [f"# Cognition metrics: {label}", "", f"{r['bodies_updated']} bodies updated, ticks {r['first_tick']}-{r['last_tick']}, {r['deaths']} deaths, {r['body_ticks']} body-ticks.", "",
             "## Goal time share (the project a body holds)", "", "| goal | share |", "|---|---|"]
    lines += [f"| {k} | {_pct(v)} |" for k, v in m["goal_time_share"].items()]
    lines += _class_table(m) + _class_notes(m) + _use_and_movement(m) + _variety_and_directives(m) + _reflexes(m)
    for title, key in (("Per kind", "by_kind"), ("End state", "state")):
        lines += ["", f"## {title}", ""]
        lines += [m[key]] if isinstance(m[key], str) else ["```json", json.dumps(m[key], indent=1, sort_keys=True), "```"]
    return "\n".join(lines) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Command line entry: write the two report files; exit 2 on an unreadable replay."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--replay", required=True, type=Path, help="directory of chunk_NNNN.json files")
    ap.add_argument("--out", required=True, type=Path, help="directory for the two report files (created)")
    ap.add_argument("--state", type=Path, help="the run's canonical state (<name>.canonical.json.gz)")
    ap.add_argument("--reflex-trace", type=Path, help="the run's reflex_trace.jsonl (written with OBS_REFLEX_TRACE on)")
    ap.add_argument("--label", help="name shown in the report title (default: the replay directory name)")
    a = ap.parse_args(argv)
    try:
        metrics = compute(a.replay, load_state(a.state) if a.state else None, reflex_trace=a.reflex_trace)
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
