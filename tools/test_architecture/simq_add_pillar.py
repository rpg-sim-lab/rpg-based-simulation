"""One anchor rule for every pillar, on every run key, from the offset-0 audit pair and the 8 runtime-seed offsets (``simq_reanchor --combined``).

TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL; method agreed by rpg-planner and testing-planner. Two inputs measured on ONE head: the audit_mode pair at
offset 0 (the run the regression test makes, ``simq_audit_rows``) and the spread rows at offsets k=1..8 (the single-trial spread kit). Per (run key, pillar):

- all 8 offsets ok, the tolerance covers 3 sd and the offset-0 run passes against the mean: the anchor is the 8-offset mean with the grade OF THE MEAN (basis ``mean``);
- the 8 offsets and the pair all no-data with one ``min_events``: a no-data anchor (basis ``no_data``);
- anything else: the anchor is the offset-0 pair's own status and value, flagged seed-dependent with ``n_ok`` and the per-offset grades (basis ``pair``).

A pillar the fixture does not hold yet (SURVIVAL) is appended last on every key. A committed row is MOVED when its own check rejects the offset-0 run. A moved row with no
written cause is held: it keeps its committed anchor and is listed (baseline_change_policy.md rules 4 and 5). Causes come from ``--rulings`` tables (``run_key``, ``pillar``,
``ruling``, ``basis``, ``commit``; only ``ruling`` = ``accepted`` counts).

Refused, nothing written (exit 2): a key without an identical audit pair; anything short of 8 completed audit_mode offsets with an end_state_hash; a spread row for a key the
fixture does not hold; a fixture pillar missing from a run; rows that carry differing ``sha`` values. Offsets that all end in one state are not refused: the column
``distinct_end_states`` shows it.
"""

from __future__ import annotations

import statistics
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from tools.test_architecture import simq_reanchor as ra
from tools.test_architecture.simq_pillar_compare import NO_DATA, OK, SCORE_ABS_FLOOR, SCORE_REL_PCT, compare_pillar

MEAN, ALL_NO_DATA, PAIR = "mean", "no_data", "pair"
ADDED, MOVED, IN_BAND, HELD = "added", "moved", "in_band", "held_no_cause"
TABLE_COLUMNS = ("run_key", "pillar", "change", "basis", "seed_dependent", "before_status", "before_grade", "before_score", "after_status", "after_grade", "after_score",
                 "offset0_grade", "offset0_score", "n_ok", "mean", "sd", "min", "max", "tolerance", "tolerance_in_sd", "tolerance_covers_3sd", "grade_of_mean",
                 "per_offset_grades", "distinct_end_states", "cause", "sha", "pair_run_id", "run_ids")
OVERALL_COLUMNS = ("run_key", "scored_before", "overall_before", "scored_after", "overall_after", "changed", "grade_after")


def _require_one_sha(rows: Iterable[Mapping[str, Any]], sha: Optional[str]) -> Optional[str]:
    seen = {row["sha"] for row in rows if row.get("sha")}
    if sha:
        seen.add(sha)
    if len(seen) > 1:
        raise ra.ReanchorRefused(f"the rows were measured on different shas: {sorted(seen)}")
    return next(iter(seen), None)


def _offset_values(run_key: str, pillar: str, runs: Mapping[int, dict]) -> List[Tuple[int, Any, Mapping[str, Any]]]:
    """``[(k, Pillar, row)]`` for k=1..8, each a completed audit_mode run holding the pillar."""
    if set(runs) != set(ra.SPREAD_OFFSETS):
        raise ra.ReanchorRefused(f"{run_key}: a spread needs exactly the offsets {list(ra.SPREAD_OFFSETS)}, has {sorted(str(k) for k in runs)}")
    out = []
    for k in ra.SPREAD_OFFSETS:
        row = runs[k]
        ra._require_audit_run(run_key, f"offset k={k}", row)
        data = row["pillars"].get(pillar)
        if data is None:
            raise ra.ReanchorRefused(f"{run_key}: offset k={k} has no {pillar} pillar")
        out.append((k, ra._row_pillar(run_key, pillar, data), row))
    return out


def _distinct_end_states(run_key: str, values: List[Tuple[int, Any, Mapping[str, Any]]]) -> int:
    hashes = [row.get("end_state_hash") for _, _, row in values]
    if not all(hashes):
        raise ra.ReanchorRefused(f"{run_key}: an offset row records no end_state_hash")
    return len(set(hashes))


def _spread_stats(values: List[Tuple[int, Any, Mapping[str, Any]]], thresholds: Mapping[str, float]) -> Dict[str, Any]:
    from src.simulation_quality.quality_report import _assign_grade  # noqa: PLC0415  (the hub's own grading)

    scores = [p.score for _, p, _ in values]   # called only when all 8 offsets are ok
    mean, sd = statistics.fmean(scores), statistics.stdev(scores)
    tolerance = max(SCORE_ABS_FLOOR, SCORE_REL_PCT * abs(mean))
    return {"mean": mean, "sd": sd, "min": min(scores), "max": max(scores), "tolerance": tolerance, "tolerance_in_sd": (tolerance / sd) if sd else float("inf"),
            "tolerance_covers_3sd": tolerance >= 3 * sd, "grade_of_mean": _assign_grade(mean, dict(thresholds))}


def _rule(run_key: str, pillar: str, values: List[Tuple[int, Any, Mapping[str, Any]]], paired: Any, thresholds: Mapping[str, float]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """``(anchor, table fields)`` of one (run key, pillar) under the one rule (module docstring)."""
    n_ok = sum(1 for _, p, _ in values if p.status == OK)
    fields: Dict[str, Any] = {"n_ok": n_ok, "per_offset_grades": "".join(p.grade if p.status == OK else "-" for _, p, _ in values), "offset0_grade": paired.grade,
                              "offset0_score": paired.score}
    if n_ok == len(values):
        stats = _spread_stats(values, thresholds)
        fields.update(stats)
        anchor = {"grade": stats["grade_of_mean"], "score": stats["mean"]}
        if stats["tolerance_covers_3sd"] and compare_pillar(pillar, ra._anchor_pillar(run_key, pillar, anchor), paired).ok:
            return anchor, {**fields, "basis": MEAN, "seed_dependent": False}
    floors = {p.min_events for _, p, _ in values} | {paired.min_events}
    if n_ok == 0 and paired.status == NO_DATA and len(floors) == 1:
        return ra._new_anchor(paired), {**fields, "basis": ALL_NO_DATA, "seed_dependent": False}
    return ra._new_anchor(paired), {**fields, "basis": PAIR, "seed_dependent": True}


def load_rulings(paths: Iterable[Path]) -> Dict[Tuple[str, str], str]:
    """``{(run_key, pillar): cause}`` from tab-separated ruling tables with a header; only rows ruled ``accepted`` give a cause."""
    causes: Dict[Tuple[str, str], str] = {}
    for path in paths:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
        head = lines[0].split("\t")
        missing = {"run_key", "pillar", "ruling", "basis"} - set(head)
        if missing:
            raise ra.ReanchorRefused(f"{path}: rulings table lacks column(s) {sorted(missing)}")
        for line in lines[1:]:
            if line.strip():
                row = dict(zip(head, line.split("\t")))
                if row["ruling"] == "accepted":
                    commit = f" ({row['commit']})" if row.get("commit") else ""
                    causes[(row["run_key"], row["pillar"])] = row["basis"] + commit
    return causes


def _sides(before: Optional[Any], after: Any) -> Dict[str, Any]:
    out = {"after_status": after.status, "after_grade": after.grade, "after_score": after.score}
    if before is not None:
        out.update(before_status=before.status, before_grade=before.grade, before_score=before.score)
    return out


def _one_key(
    run_key: str, committed: Mapping[str, Any], pair: Mapping[int, dict], spread: Mapping[int, dict], thresholds: Mapping[str, float], causes: Mapping[Tuple[str, str], str],
) -> Tuple[Dict[str, Any], List[dict]]:
    audit = ra.audit_values(run_key, pair)
    lacking = sorted(set(committed) - set(audit))
    if lacking:
        raise ra.ReanchorRefused(f"{run_key}: the audit_mode pair has no {', '.join(lacking)} pillar")
    pillars = list(committed) + [name for name in audit if name not in committed]
    anchors: Dict[str, Any] = {}
    lines: List[dict] = []
    for pillar in pillars:
        values = _offset_values(run_key, pillar, spread)
        paired = ra._row_pillar(run_key, pillar, audit[pillar])
        anchor, fields = _rule(run_key, pillar, values, paired, thresholds)
        before = ra._anchor_pillar(run_key, pillar, committed[pillar]) if pillar in committed else None
        cause = causes.get((run_key, pillar), "")
        if before is None:
            change = ADDED
        elif compare_pillar(pillar, before, paired).ok:
            change = IN_BAND
        else:
            change = MOVED if cause else HELD
        anchors[pillar] = dict(committed[pillar]) if change == HELD else anchor
        lines.append({**fields, **_sides(before, ra._anchor_pillar(run_key, pillar, anchor)), "run_key": run_key, "pillar": pillar, "change": change, "cause": cause,
                      "distinct_end_states": _distinct_end_states(run_key, values), "pair_run_id": pair[1].get("run_id"),
                      "run_ids": ",".join(str(row.get("run_id")) for _, _, row in values)})
    return anchors, lines


def combined(
    fixture: Mapping[str, Any], pair_rows: Mapping[str, Mapping[int, dict]], spread_rows: Mapping[str, Mapping[int, dict]], thresholds: Mapping[str, float],
    causes: Mapping[Tuple[str, str], str], sha: Optional[str] = None,
) -> Tuple[Dict[str, Any], List[dict]]:
    """``(new fixture, table rows)``: every run key and every pillar under one rule. For a held row the table's ``after_*`` cells show what was NOT written."""
    keys = [k for k in fixture if not k.startswith("_")]
    unknown = sorted(set(spread_rows) - set(keys))
    if unknown:
        raise ra.ReanchorRefused(f"spread rows for key(s) the fixture does not hold: {unknown}")
    all_rows = [row for rows in (pair_rows, spread_rows) for runs in rows.values() for row in runs.values()]
    sha = _require_one_sha(all_rows, sha)
    new = dict(fixture)
    table: List[dict] = []
    refused: List[str] = []
    for run_key in keys:
        try:
            new[run_key], lines = _one_key(run_key, fixture[run_key], pair_rows.get(run_key, {}), spread_rows.get(run_key, {}), thresholds, causes)
        except ra.ReanchorRefused as exc:
            refused.append(str(exc))
            continue
        table.extend({**line, "sha": sha} for line in lines)
    if refused:
        raise ra.ReanchorRefused(f"{len(refused)} key(s) refused:\n" + "\n".join(refused))
    return new, table


def overall_presence(fixture: Mapping[str, Any], pillar: str, pair_rows: Mapping[str, Mapping[int, dict]]) -> List[dict]:
    """Per key, whether there is an overall grade without and with ``pillar`` counted: at least half of the weighted pillars have data (``quality_report._enough_pillars``;
    every pillar weighs non-zero in every profile)."""
    out = []
    for run_key in (k for k in fixture if not k.startswith("_")):
        row = pair_rows[run_key][1]
        ok = {name: data.get("status", OK) == OK for name, data in row["pillars"].items()}
        others = [value for name, value in ok.items() if name != pillar]
        before, after = sum(others) * 2 >= len(others), sum(ok.values()) * 2 >= len(ok)
        grade = (row.get("overall") or [None])[0]
        out.append({"run_key": run_key, "scored_before": sum(others), "overall_before": before, "scored_after": sum(ok.values()), "overall_after": after,
                    "changed": before != after, "grade_after": grade})
    return out


def tsv(columns: Tuple[str, ...], table: Iterable[Mapping[str, Any]]) -> str:
    def cell(value: Any) -> str:
        return "" if value is None else str(value)

    return "\t".join(columns) + "\n" + "".join("\t".join(cell(row.get(c)) for c in columns) + "\n" for row in table)
