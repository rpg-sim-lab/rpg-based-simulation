"""SimQ nightly: run every anchored key at k0, list its moves against the pins and last night, go red for a dramatic change or a failed run.

TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE. The judgement against the pins is ``simq_pillar_compare.compare_pillar``
(the rule the pytest anchor tests use), so the two can never disagree about what a pin move is. Against last night a pillar moved when its grade letter
changes, its status flips, or its score moves by more than max(0.05, 20% of last night's score). Moves are listed and raise no alarm: the night is red only
when ``dramatic_changes`` fires (a whole pillar, over all pinned keys that ran both nights), a pinned run failed, or there is no earlier night to compare with (the baseline lookup failed, or it found none; a night that found none
still uploads its rows, so the next night has one)
(TCK-20261225-THE-SIMQ-NIGHTLY-GOES-RED-ONLY-FOR-A-DRAMATIC-CHANGE-OR-A-FAILED-RUN). ``compare``/``report``/``plan``/``merge-range`` import
nothing from src; only ``run`` and ``confirm`` start simulations (fresh subprocess per key).

Rows document: ``{"sha": str, "rows": [{key, pillar, status, grade, score, min_events, events}], "failures": [{key, reason}]}``.

The plan also runs each anchored 200-tick key at 1,000 ticks, without a pin (``long_keys``). ``collect`` marks their rows and failures ``"unpinned": true``;
``compare`` only counts them in ``result["long"]``: never against a pin or last night, never red.

CLI::

    python tools/rpg_measure/simq_nightly.py plan --shards 4 --sha SHA --out plan.json
    python tools/rpg_measure/simq_nightly.py run --plan plan.json --shard 0 --workers 2 --out rows-0.json
    python tools/rpg_measure/simq_nightly.py compare --plan plan.json --rows-dir DIR --shard-results 0=success,1=failure [--previous prev.json] --out result.json
    python tools/rpg_measure/simq_nightly.py baseline --out prev.json --exclude-run-id ID
    python tools/rpg_measure/simq_nightly.py report --result result.json
    python tools/rpg_measure/simq_nightly.py confirm --keys K --out confirm.json

``confirm`` runs from a COPY of this script taken from the dispatch ref (the workflow copies it to $RUNNER_TEMP and runs it with PYTHONPATH=.), so it works on a
checked-out sha that has no such script. The copy still imports ``tools.test_architecture.simq_pillar_compare``, ``simq_run_record`` and ``tools.evaluate_simq``
from the checkout: the earliest supported sha is df3cb7256 (2026-10-19, adds ``simq_run_record``; ``simq_pillar_compare`` is c3f6202b9, ``evaluate_simq`` 6e25d4f28).
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.test_architecture.simq_pillar_compare import (  # noqa: E402
    GRADE_ORDER, NO_DATA, OK, SCORE_ABS_FLOOR, SCORE_REL_PCT, Pillar, anchor_grade_label, compare_pillar, parse_anchor, parse_report_pillar,
)

ANCHORS = Path("tests/simulation_quality/fixtures/grade_anchors.json")
SPREAD_OFFSETS = tuple(range(1, 9))  # confirm: anchor seed + k, as the re-anchor spread kit
MERGE_SCOPE = ("src/", "data/", "config/simulation_quality/")
OWN_CAUSE = ("src/simulation_quality/", "tests/simulation_quality/fixtures/grade_anchors.json", "tests/simulation_quality/fixtures/at_the_line_cells.json")

# owner #1093 8052442722: a pillar is a dramatic change when this share of its runs lost data, or moved a grade the same way, counted over this many runs or more.
DRAMATIC_SHARE = 0.5
DRAMATIC_MIN_RUNS = 10

NO_EARLIER_NIGHT = "no earlier night to compare with"

Cell = Tuple[str, str]


def anchor_keys(anchors: Mapping[str, Any]) -> List[str]:
    return [k for k in anchors if not k.startswith("_")]


def ticks_of(key: str) -> int:
    return int(key.rsplit("_", 1)[1].rstrip("t"))


def long_keys(keys: Sequence[str]) -> List[str]:
    """The 1,000-tick key of every anchored 200-tick key that has no 1,000-tick anchor of its own. These run without a pin."""
    anchored = set(keys)
    longer = (f"{k.rsplit('_', 1)[0]}_1000t" for k in keys if ticks_of(k) == 200)
    return [k for k in dict.fromkeys(longer) if k not in anchored]


def plan_shards(keys: Sequence[str], count: int) -> List[List[str]]:
    """Keys dealt round-robin after sorting by ticks, longest first, so the shards cost about the same."""
    ordered = sorted(keys, key=lambda k: (-ticks_of(k), k))
    return [ordered[i::count] for i in range(count)]


# --- rows -----------------------------------------------------------------------------------------------------------------------------------------------


def report_rows(key: str, report: Mapping[str, Any]) -> List[Dict[str, Any]]:
    rows = []
    for name, data in report.get("pillars", {}).items():
        p = parse_report_pillar(name, data)
        floor = p.min_events if p.status == NO_DATA else p.report_min_events
        rows.append({"key": key, "pillar": name, "status": p.status, "grade": p.grade, "score": p.score, "min_events": floor, "events": p.event_count})
    return rows


def _row_pillar(row: Mapping[str, Any]) -> Pillar:
    data = {"status": row["status"], "grade": row.get("grade"), "normalized_score": row.get("score"), "min_events": row.get("min_events"), "events": row.get("events")}
    return parse_report_pillar(row["pillar"], {k: v for k, v in data.items() if v is not None})


def run_key(key: str, work: Path) -> Dict[str, Any]:
    """One anchored key at k0 in a fresh process; ``{"rows": [...]}`` or ``{"failure": reason}`` (never a skip)."""
    from tools.evaluate_simq import _parse_run_key, _resolve_world_name

    try:
        profile, seed, ticks = _parse_run_key(key)
        world = _resolve_world_name(profile)
    except ValueError as exc:
        return {"failure": f"cannot resolve the key: {exc}"}
    return _calibrate(key, world, profile, seed, ticks, work)


def _calibrate(key: str, world: str, profile: str, seed: int, ticks: int, work: Path) -> Dict[str, Any]:
    out = work / f"{key}_s{seed}"
    cmd = [sys.executable, "-m", "tools.calibrate_simq", "--name", world, "--profile", profile, "--seed", str(seed), "--ticks", str(ticks),
           "--output", str(out), "--audit-mode"]
    done = subprocess.run(cmd, capture_output=True, text=True, check=False)
    report_path = out / "quality_report.json"
    if done.returncode != 0 or not report_path.exists():
        return {"failure": f"calibrate_simq rc={done.returncode}: {(done.stderr or done.stdout)[-300:].strip()}"}
    from tools.test_architecture.simq_pillar_compare import HostIndependenceRefused, require_host_independent
    from tools.test_architecture.simq_run_record import load_sidecar

    try:
        require_host_independent(key, load_sidecar(out))
        return {"rows": report_rows(key, json.loads(report_path.read_text(encoding="utf-8")))}
    except (HostIndependenceRefused, ValueError) as exc:
        return {"failure": str(exc)[:300]}


def run_shard(keys: Sequence[str], sha: str, workers: int, work: Path) -> Dict[str, Any]:
    work.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda k: run_key(k, work), keys))
    doc: Dict[str, Any] = {"sha": sha, "rows": [], "failures": []}
    for key, res in zip(keys, results):
        doc["rows"].extend(res.get("rows", []))
        if "failure" in res:
            doc["failures"].append({"key": key, "reason": res["failure"]})
    return doc


def collect(plan: Mapping[str, Any], rows_dir: Path, shard_results: Mapping[int, str]) -> Dict[str, Any]:
    """One document from the shard files that exist; every planned key without rows becomes a run failure naming its shard."""
    doc: Dict[str, Any] = {"sha": plan["sha"], "rows": [], "failures": []}
    unpinned = set(plan.get("unpinned", []))
    for index, keys in enumerate(plan["shards"]):
        path = rows_dir / f"rows-{index}.json"
        part = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"rows": [], "failures": []}
        doc["rows"].extend(part["rows"])
        doc["failures"].extend(part["failures"])
        seen = {r["key"] for r in part["rows"]} | {f["key"] for f in part["failures"]}
        for key in keys:
            if key not in seen:
                doc["failures"].append({"key": key, "reason": f"shard {index} {shard_results.get(index, 'missing')}"})
    for entry in doc["rows"] + doc["failures"]:
        if entry["key"] in unpinned:
            entry["unpinned"] = True
    return doc


# --- comparison -----------------------------------------------------------------------------------------------------------------------------------------


def moved_between(prev: Pillar, now: Pillar) -> Optional[str]:
    """``status``, ``grade`` or ``score`` when ``now`` moved against ``prev``; ``None`` when it did not."""
    if prev.status != now.status:
        return "status"
    if prev.status != OK:
        return None
    if prev.grade != now.grade:
        return "grade"
    if abs(now.score - prev.score) > max(SCORE_ABS_FLOOR, SCORE_REL_PCT * abs(prev.score)):
        return "score"
    return None


def _by_cell(doc: Optional[Mapping[str, Any]]) -> Dict[Cell, Pillar]:
    if not doc:
        return {}
    return {(r["key"], r["pillar"]): _row_pillar(r) for r in doc["rows"] if not r.get("unpinned")}


def dramatic_changes(now: Mapping[Cell, Pillar], before: Mapping[Cell, Pillar], keys: Sequence[str]) -> List[Dict[str, Any]]:
    """Per pillar, over ``keys`` (pinned, run on both nights): ``data-lost`` among the runs that had data (all of them when fewer than
    ``DRAMATIC_MIN_RUNS`` had any), ``grade-up``/``grade-down`` among the runs with data both nights (only from ``DRAMATIC_MIN_RUNS`` runs)."""
    ran = set(keys)
    pairs: Dict[str, List[Tuple[Pillar, Pillar]]] = {}
    for cell, prev in before.items():
        if cell[0] in ran and cell in now and prev.status == OK:
            pairs.setdefault(cell[1], []).append((prev, now[cell]))
    found: List[Dict[str, Any]] = []
    for pillar, had in sorted(pairs.items()):
        lost = sum(live.status != OK for _, live in had)
        if lost >= (DRAMATIC_SHARE * len(had) if len(had) >= DRAMATIC_MIN_RUNS else len(had)):
            found.append({"pillar": pillar, "rule": "data-lost", "count": lost, "of": len(had)})
        steps = [GRADE_ORDER.index(live.grade) - GRADE_ORDER.index(prev.grade) for prev, live in had if live.status == OK]
        if len(steps) >= DRAMATIC_MIN_RUNS:
            for rule, count in (("grade-up", sum(s > 0 for s in steps)), ("grade-down", sum(s < 0 for s in steps))):
                if count >= DRAMATIC_SHARE * len(steps):
                    found.append({"pillar": pillar, "rule": rule, "count": count, "of": len(steps)})
    return found


def _cell(key: str, pillar: str, kind: str, detail: str) -> Dict[str, str]:
    return {"key": key, "pillar": pillar, "kind": kind, "detail": detail, "id": f"{key}/{pillar}/{kind}"}


def compare(anchors: Mapping[str, Any], tonight: Mapping[str, Any], previous: Optional[Mapping[str, Any]], baseline_failure: Optional[str] = None) -> Dict[str, Any]:
    """Classify every anchored (key, pillar). New and improved are moves against last night; known is out of the pins both nights with no move between.
    The moves are a listing: ``red`` comes only from ``dramatic_changes``, a failed pinned run and no earlier night (``previous`` is ``None``).

    ``baseline_failure`` (the baseline lookup failed, which is not the same as there being none) makes the night red as a run failure ``baseline``."""
    now, before = _by_cell(tonight), _by_cell(previous)
    failed = {f["key"]: f["reason"] for f in tonight["failures"] if not f.get("unpinned")}
    result: Dict[str, Any] = {
        "sha": tonight["sha"], "previous_sha": previous["sha"] if previous else None, "baseline": previous is not None,
        "new": [], "known": [], "improved": [], "status_flips": [], "pins_only": [], "no_baseline_row": [], "failures": [{"key": k, "reason": r} for k, r in failed.items()],
        "cells": 0, "keys": len(anchor_keys(anchors)), "baseline_failed": baseline_failure is not None,
    }
    if baseline_failure is not None:
        result["failures"].append({"key": "baseline", "reason": baseline_failure})
    for key in anchor_keys(anchors):
        if key in failed:
            continue
        for pillar, raw in anchors[key].items():
            result["cells"] += 1
            anchor, live = parse_anchor(pillar, raw), now.get((key, pillar))
            verdict = compare_pillar(pillar, anchor, live)
            if live is None:
                result["failures"].append({"key": key, "reason": f"no {pillar} row"})
                continue
            out_of_pins = not verdict.ok
            if previous is None:
                if out_of_pins:
                    result["pins_only"].append(_cell(key, pillar, verdict.code, anchor_grade_label(pillar, raw) + " -> " + _show(live)))
                continue
            prev = before.get((key, pillar))
            if prev is None:  # a missing or failed baseline row is judged against the pins only, never a move
                if out_of_pins:
                    result["no_baseline_row"].append(_cell(key, pillar, verdict.code, anchor_grade_label(pillar, raw) + " -> " + _show(live)))
                continue
            kind = moved_between(prev, live)
            was_out = not compare_pillar(pillar, anchor, prev).ok
            detail = f"{_show(prev)} -> {_show(live)} (pin {anchor_grade_label(pillar, raw)})"
            if kind == "status":
                result["status_flips"].append(_cell(key, pillar, "status", detail))
            elif kind and was_out and not out_of_pins:
                result["improved"].append(_cell(key, pillar, "improved", detail))
            elif kind:
                result["new"].append(_cell(key, pillar, verdict.code if out_of_pins else "drift", detail))
            elif out_of_pins and not was_out:
                result["new"].append(_cell(key, pillar, verdict.code, detail))
            elif out_of_pins:
                result["known"].append(_cell(key, pillar, verdict.code, detail))
    ran_before = {f["key"] for f in previous["failures"]} if previous else set()
    ran = [k for k in anchor_keys(anchors) if k not in failed and k not in ran_before]
    result["dramatic"] = dramatic_changes(now, before, ran)
    result["red"] = bool(result["dramatic"] or result["failures"] or previous is None)
    long = long_summary(tonight)
    if long:
        result["long"] = long
    return result


def long_summary(doc: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    """Per pillar, how many keys without a pin have a score, beside the pinned 200-tick keys; the failed ones by name. ``None`` when there are none."""
    entries = doc["rows"] + doc["failures"]
    long = {e["key"] for e in entries if e.get("unpinned")}
    if not long:
        return None
    short = {e["key"] for e in entries if not e.get("unpinned") and ticks_of(e["key"]) == 200}
    pillars: Dict[str, List[int]] = {}
    for r in doc["rows"]:
        counts = pillars.setdefault(r["pillar"], [0, 0])
        if r["status"] == OK and (r["key"] in long or r["key"] in short):
            counts[0 if r["key"] in long else 1] += 1
    return {"keys": len(long), "short_keys": len(short), "pillars": pillars, "failures": [{"key": f["key"], "reason": f["reason"]} for f in doc["failures"] if f.get("unpinned")]}


def _show(p: Pillar) -> str:
    return f"{p.grade}({p.score:.3f})" if p.status == OK else NO_DATA


def tracked_state(result: Mapping[str, Any]) -> Dict[str, str]:
    """What the rolling issue follows: the reasons for a red night, as ``pillar/(all keys)/rule`` and ``key/(all)/failure``. A move is not tracked."""
    tracked = {f"{d['pillar']}/(all keys)/{d['rule']}": f"{d['count']} of {d['of']} runs" for d in result["dramatic"]}
    if not result["baseline"] and not result["baseline_failed"]:
        tracked["baseline/(all)/no-earlier-night"] = NO_EARLIER_NIGHT
    tracked.update({f"{f['key']}/(all)/failure": f["reason"] for f in result["failures"]})  # one id per key, so a key that keeps failing posts once
    return tracked


# --- merge range ----------------------------------------------------------------------------------------------------------------------------------------


def merge_range(repo: Path, old: str, new: str, scope: Tuple[str, ...] = MERGE_SCOPE) -> List[Dict[str, Any]]:
    """First-parent merges ``old..new`` that touch ``scope`` (src/, data/ or config/simulation_quality/ by default); one that touches a scorer or the anchors is its own cause."""
    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout

    merges = []
    for line in git("log", "--first-parent", "--format=%H\x1f%s", f"{old}..{new}").splitlines():
        sha, _, subject = line.partition("\x1f")
        files = git("diff", "--name-only", f"{sha}^1", sha).split()
        if not any(f.startswith(scope) for f in files):
            continue
        merges.append({"sha": sha, "subject": subject, "own_cause": any(f.startswith(OWN_CAUSE) for f in files), "files": len(files)})
    return merges


# --- report ---------------------------------------------------------------------------------------------------------------------------------------------


def _section(title: str, cells: Sequence[Mapping[str, str]], limit: int = 60) -> List[str]:
    if not cells:
        return []
    lines = [f"### {title} ({len(cells)})", ""]
    lines += [f"- `{c['key']}` {c['pillar']} [{c['kind']}]: {c['detail']}" for c in cells[:limit]]
    if len(cells) > limit:
        lines.append(f"- ... and {len(cells) - limit} more (all in the rows artifact)")
    return lines + [""]


def _long_section(long: Optional[Mapping[str, Any]]) -> List[str]:
    if not long:
        return []
    lines = [f"### Keys without a pin, at 1,000 ticks ({long['keys']}): no alarm", "",
             f"| pillar | scored at 1,000 ticks (of {long['keys']}) | scored at 200 ticks (of {long['short_keys']}) |", "|---|---|---|"]
    lines += [f"| {name} | {n} | {m} |" for name, (n, m) in sorted(long["pillars"].items())]
    if long["failures"]:
        lines += ["", f"Failed runs among them ({len(long['failures'])}):", ""] + [f"- `{f['key']}`: {f['reason']}" for f in long["failures"]]
    return lines + [""]


def render_report(result: Mapping[str, Any], merges: Sequence[Mapping[str, Any]], wall_seconds: Optional[float] = None) -> str:
    lines = [f"## SimQ nightly, head `{result['sha']}`", "",
             f"{result['keys']} keys, {result['cells']} pillar rows" + (f", wall time {wall_seconds / 60:.1f} min" if wall_seconds else "") + ".", ""]
    if not result["baseline"]:
        lines += ["**No baseline tonight** (first night, or the previous artifact is missing or expired): every out-of-pins pillar is listed against the pins only; nothing is NEW.", ""]
    else:
        lines += [f"Baseline: the previous scheduled run, head `{result['previous_sha']}`.", ""]
    reasons = [f"- {d['pillar']}: {d['rule']}, {d['count']} of {d['of']} runs" for d in result["dramatic"]]
    reasons += [f"- {len(result['failures'])} run failure(s), listed below"] if result["failures"] else []
    reasons += [f"- {NO_EARLIER_NIGHT}: nothing was compared"] if not result["baseline"] and not result.get("baseline_failed") else []
    lines += ["**RED**, because:", "", *reasons, ""] if result["red"] else ["**GREEN**: no dramatic change and no failed run.", ""]
    lines += _section("Run failures", [{"key": f["key"], "pillar": "(all)", "kind": "failure", "detail": f["reason"]} for f in result["failures"]])
    lines += _long_section(result.get("long"))
    lines += ["## Moves: listed only, they raise no alarm", "",
              f"{len(result['new'])} NEW, {len(result['status_flips'])} status flip(s), {len(result['known'])} KNOWN, {len(result['improved'])} improved.", ""]
    lines += _section("NEW moves against last night", result["new"])
    lines += _section("Status flips (scored <-> no-data) against last night", result["status_flips"])
    lines += _section("Improved: back inside the pins (not a regression)", result["improved"])
    lines += _section("KNOWN: outside the pins both nights, no move between", result["known"])
    lines += _section("Against the pins only (no baseline tonight)", result["pins_only"])
    lines += _section("No baseline row for this pillar (judged against the pins only, never a move)", result["no_baseline_row"])
    if result["new"] or result["improved"] or result["status_flips"]:
        lines += ["### Merges on main since the previous night that touch src/, data/ or config/simulation_quality/ (listed only, no alarm)", ""]
        lines += [f"- `{m['sha'][:10]}` {m['subject']}" + ("  **touches a scorer or the anchors: its own cause**" if m["own_cause"] else "") for m in merges] or ["- none"]
        lines.append("")
    return "\n".join(lines)


# --- rolling issue --------------------------------------------------------------------------------------------------------------------------------------

ISSUE_LABEL = "simq-nightly"
ISSUE_MARKER = "<!-- simq-nightly-tracker -->"


def issue_title(count: int) -> str:
    return f"SimQ nightly: {count} reason(s) for a red night on main"


def post_issue(client, result: Mapping[str, Any], run_id: str, repo: str) -> str:
    """Scheduled runs on main only: the generic rolling-issue core with the reasons for a red night as the tracked set (a green night closes the issue)."""
    from tools.test_architecture.rpg_gate_issue import run_tracker

    tracked = tracked_state(result)
    body = "\n".join([
        ISSUE_MARKER,
        f"Latest scheduled run: [{run_id}](https://github.com/{repo}/actions/runs/{run_id}), head `{result['sha']}`. Advisory. Tracked: every reason for a red night.",
        "", render_report(result, []), "```json", json.dumps({"tracked": tracked}, sort_keys=True, indent=2), "```",
    ])
    return run_tracker(client, tracked, body, run_id, result["sha"], label=ISSUE_LABEL, marker=ISSUE_MARKER, title_fn=issue_title)


# --- confirm --------------------------------------------------------------------------------------------------------------------------------------------


def median_move(old: Mapping[str, Sequence[float]], new: Mapping[str, Sequence[float]]) -> Dict[str, float]:
    """Per pillar: median score on the new sha minus median on the old sha, over the k=1..8 runs."""
    return {p: round(statistics.median(new[p]) - statistics.median(old[p]), 4) for p in old if p in new and old[p] and new[p]}


def confirm_key(key: str, work: Path) -> Dict[str, List[float]]:
    from tools.evaluate_simq import _parse_run_key, _resolve_world_name

    profile, seed, ticks = _parse_run_key(key)
    world = _resolve_world_name(profile)
    scores: Dict[str, List[float]] = {}
    for k in SPREAD_OFFSETS:
        res = _calibrate(key, world, profile, seed + k, ticks, work)
        if "failure" in res:
            raise RuntimeError(f"{key} k={k}: {res['failure']}")
        for row in res["rows"]:
            if row["status"] == OK:
                scores.setdefault(row["pillar"], []).append(row["score"])
    return scores


# --- baseline -------------------------------------------------------------------------------------------------------------------------------------------


def _gh(args: List[str]) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True, timeout=300).stdout


def pick_baseline(runs: Sequence[Mapping[str, Any]], has_artifact, exclude_run_id: str = "") -> Optional[Mapping[str, Any]]:
    """The newest COMPLETED scheduled main run (any conclusion, this run excluded) whose rows artifact exists; ``runs`` is newest first.

    A red night must be able to become the baseline, else a NEW move would stay NEW every night. A dispatch (confirm_keys, a demo) is never one."""
    for run_ in runs:
        if run_.get("event") != "schedule" or run_.get("status") != "completed" or str(run_.get("databaseId")) == str(exclude_run_id):
            continue
        if has_artifact(run_["databaseId"]):
            return run_
    return None


def fetch_baseline(out: Path, exclude_run_id: str, gh=_gh) -> Tuple[str, str]:
    """``(kind, message)``: ``ok`` (rows written to ``out``), ``none`` (no earlier scheduled run has an unexpired rows artifact: a new baseline starts) or ``failed``.

    A lookup that fails (API error, an artifact that is listed but will not download) is ``failed``, never ``none``: judging that night against the pins only would
    upload rows that the next night then trusts, so a real move would never be NEW (testing-planner B5). Never raises."""
    try:
        runs = json.loads(gh(["run", "list", "--workflow", "simq-nightly.yml", "--branch", "main", "--event", "schedule", "--status", "completed", "--limit", "20",
                              "--json", "databaseId,event,status,conclusion,headSha"]))

        def has_artifact(run_id: Any) -> bool:
            listing = json.loads(gh(["api", f"repos/{{owner}}/{{repo}}/actions/runs/{run_id}/artifacts?per_page=100"]))
            if not any(a["name"] == "simq-nightly-rows" and not a["expired"] for a in listing["artifacts"]):
                return False  # no artifact (or an expired one): a missed or old night, try the next older run
            gh(["run", "download", str(run_id), "-n", "simq-nightly-rows", "-D", str(out.parent / f"baseline-{run_id}")])  # a failure here raises: lookup failed
            return True

        picked = pick_baseline(runs, has_artifact, exclude_run_id)
        if picked is None:
            return "none", "no baseline: no earlier scheduled run has an unexpired rows artifact"
        out.write_text((out.parent / f"baseline-{picked['databaseId']}" / "rows.json").read_text(encoding="utf-8"), encoding="utf-8")
        return "ok", f"baseline: scheduled run {picked['databaseId']} ({picked['conclusion']}), head {picked['headSha']}"
    except (subprocess.SubprocessError, OSError, ValueError, KeyError) as exc:
        return "failed", f"baseline lookup failed ({type(exc).__name__}: {str(exc)[:120]})"


# --- CLI ------------------------------------------------------------------------------------------------------------------------------------------------


def inject_move(doc: Dict[str, Any]) -> Dict[str, Any]:
    """The red-demo fixture of a dispatch: the pillar with the most scored pinned rows loses its data in all of them, so ``data-lost`` fires."""
    scored = [r for r in doc["rows"] if r["status"] == OK and not r.get("unpinned")]
    if scored:
        names = [r["pillar"] for r in scored]
        pillar = max(sorted(set(names)), key=names.count)
        for r in scored:
            if r["pillar"] == pillar:
                r.update(status=NO_DATA, grade=None, score=None, min_events=(r.get("events") or 0) + 1)
    return doc


def confirm_report(old: Mapping[str, Mapping[str, Sequence[float]]], new: Mapping[str, Mapping[str, Sequence[float]]]) -> str:
    lines = ["## SimQ confirm: median score move over k=1..8 (new sha minus old sha)", ""]
    for key in old:
        moves = median_move(old[key], new.get(key, {}))
        lines.append(f"- `{key}`: " + (", ".join(f"{p} {m:+.4f}" for p, m in sorted(moves.items())) or "no scored pillar on both shas"))
    return "\n".join(lines)


def _load(path: Optional[str]) -> Optional[Dict[str, Any]]:
    return json.loads(Path(path).read_text(encoding="utf-8")) if path and Path(path).exists() else None


def _parse_results(text: str) -> Dict[int, str]:
    return {int(a): b for a, _, b in (part.partition("=") for part in text.split(",") if part)}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("--shards", type=int, default=4); p.add_argument("--sha", required=True); p.add_argument("--out", required=True)
    r = sub.add_parser("run"); r.add_argument("--plan", required=True); r.add_argument("--shard", type=int, required=True)
    r.add_argument("--workers", type=int, default=2); r.add_argument("--out", required=True); r.add_argument("--work", default="simq-nightly-work")
    c = sub.add_parser("compare"); c.add_argument("--plan", required=True); c.add_argument("--rows-dir", required=True); c.add_argument("--shard-results", default="")
    c.add_argument("--previous"); c.add_argument("--out", required=True); c.add_argument("--anchors", default=str(ANCHORS)); c.add_argument("--combined-out"); c.add_argument("--inject-fixture", action="store_true"); c.add_argument("--baseline-failure")
    rp = sub.add_parser("report"); rp.add_argument("--result", required=True); rp.add_argument("--repo", default="."); rp.add_argument("--wall-seconds", type=float)
    po = sub.add_parser("post"); po.add_argument("--result", required=True); po.add_argument("--repo", required=True); po.add_argument("--run-id", required=True)
    b = sub.add_parser("baseline"); b.add_argument("--out", required=True); b.add_argument("--exclude-run-id", default="")
    cr = sub.add_parser("confirm-report"); cr.add_argument("--old", required=True); cr.add_argument("--new", required=True)
    cf = sub.add_parser("confirm"); cf.add_argument("--keys", nargs="+", required=True); cf.add_argument("--out", required=True); cf.add_argument("--work", default="simq-confirm-work")
    args = parser.parse_args(argv)

    if args.cmd == "plan":
        keys = anchor_keys(json.loads(ANCHORS.read_text(encoding="utf-8")))
        longer = long_keys(keys)
        plan = {"sha": args.sha, "shards": plan_shards(keys + longer, args.shards), "unpinned": longer}
        Path(args.out).write_text(json.dumps(plan, indent=1), encoding="utf-8")
    elif args.cmd == "run":
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        doc = run_shard(plan["shards"][args.shard], plan["sha"], args.workers, Path(args.work))
        Path(args.out).write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")
        print(f"shard {args.shard}: {len(doc['rows'])} rows, {len(doc['failures'])} failure(s)")
    elif args.cmd == "compare":
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        combined = collect(plan, Path(args.rows_dir), _parse_results(args.shard_results))
        combined = inject_move(combined) if args.inject_fixture else combined
        if args.combined_out:
            Path(args.combined_out).write_text(json.dumps(combined, sort_keys=True), encoding="utf-8")
        result = compare(json.loads(Path(args.anchors).read_text(encoding="utf-8")), combined, _load(args.previous), args.baseline_failure)
        result["tracked"] = tracked_state(result)
        Path(args.out).write_text(json.dumps(result, indent=1, sort_keys=True), encoding="utf-8")
        print(f"red={result['red']} new={len(result['new'])} known={len(result['known'])} failures={len(result['failures'])}")
    elif args.cmd == "post":
        from tools.test_architecture.slow_regression_report import GhClient

        print(post_issue(GhClient(args.repo, ISSUE_LABEL, "SimQ nightly: reasons for a red night"), json.loads(Path(args.result).read_text(encoding="utf-8")), args.run_id, args.repo))
    elif args.cmd == "baseline":
        kind, message = fetch_baseline(Path(args.out), args.exclude_run_id)
        print(message)
        return 3 if kind == "failed" else 0
    elif args.cmd == "report":
        result = json.loads(Path(args.result).read_text(encoding="utf-8"))
        merges: List[Dict[str, Any]] = []
        if result["previous_sha"] and (result["new"] or result["improved"] or result["status_flips"]):
            merges = merge_range(Path(args.repo), result["previous_sha"], result["sha"])
        print(render_report(result, merges, args.wall_seconds))
    elif args.cmd == "confirm-report":
        print(confirm_report(json.loads(Path(args.old).read_text(encoding="utf-8")), json.loads(Path(args.new).read_text(encoding="utf-8"))))
    else:
        work = Path(args.work)
        doc = {key: confirm_key(key, work) for key in args.keys}
        Path(args.out).write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
