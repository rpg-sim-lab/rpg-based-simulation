"""One anchor rule for every pillar, on every run key, from the offset-0 audit pair and the 8 runtime-seed offsets (``simq_reanchor --combined``).

TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL; method agreed by rpg-planner and testing-planner. Two inputs measured on ONE head: the audit_mode pair at
offset 0 (the run the regression test makes, ``simq_audit_rows``) and the spread rows at offsets k=1..8 (the single-trial spread kit). Per (run key, pillar):

- all 8 offsets ok, the tolerance covers 3 sd and the offset-0 run passes against the mean: the anchor is the 8-offset mean with the grade OF THE MEAN (basis ``mean``);
- the 8 offsets and the pair all no-data with one ``min_events``: a no-data anchor (basis ``no_data``);
- the nine runs (the pair is offset 0) hold both ok and no-data AND the cell is on the approved list (``AT_THE_LINE_CELLS_PATH``): an at_the_line anchor (basis ``at_the_line``, owner ruling #1093 7695079193). Its score is the mean of the
  ok k=1..8 scores (offset 0's when only offset 0 is ok) with the grade OF THE MEAN, and offset 0's own value when offset 0 is ok but would fail that mean; its range is the
  nine runs' event counts. It is always written, never held, and comes before the other rules (identical offsets too); a committed at_the_line cell that no longer
  straddles goes back to the rules here, and one that is no-data in all nine runs is moved only with a ruled cause. A straddling cell that is not on the list takes the
  other rules (so it is held unless in band or ruled);
- anything else, and a key whose 8 offsets all end in one state (``offsets identical``): the anchor is the offset-0 pair's own status and value (basis ``pair``).

A pillar the fixture does not hold yet (SURVIVAL) is appended last on every key. A committed row is ``in_band`` only when BOTH the offset-0 run and the new anchor pass against
it; otherwise it has MOVED and needs a cause. A cause comes from a ruling table AND the rows that ruling was made on (``--ruling table.tsv ruled_rows.jsonl``): only a row ruled
``accepted`` counts, and only while the new offset-0 value still passes against the ruled value. A moved row without a cause is held: it keeps its committed anchor and is listed
(baseline_change_policy.md rules 4 and 5), as ``held_moved_since_ruling`` when a ruling exists for an older value.

Refused, nothing written (exit 2): a key without an identical audit pair; anything short of 8 completed audit_mode offsets with an end_state_hash; a row (pair or offset) that
does not carry ``--sha``; a fixture whose anchors differ from those committed at that sha; a spread row for a key the fixture does not hold; a fixture pillar missing from a run;
no key at all whose offsets reach more than one end state (the runtime seed did not work). The written fixture's ``_note`` states the combined method.
"""

from __future__ import annotations

import json
import statistics
import subprocess
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from tools.test_architecture import simq_reanchor as ra
from tools.test_architecture.simq_pillar_compare import AT_THE_LINE, NO_DATA, OK, SCORE_ABS_FLOOR, SCORE_REL_PCT, compare_pillar

MEAN, ALL_NO_DATA, PAIR = "mean", "no_data", "pair"
STRADDLES_CAUSE = "at the line: the nine runs straddle min_events (owner #1093 7695079193)"
ADDED, MOVED, IN_BAND, HELD, HELD_SINCE_RULING = "added", "moved", "in_band", "held_no_cause", "held_moved_since_ruling"
AT_LINE = "written_at_the_line"
ONE_END_STATE = "offsets identical"
IN_BAND_CAUSE = "in band: offset 0 and the 8-offset mean both pass against the old anchor; re-measured with the combined method"
ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = "tests/simulation_quality/fixtures/grade_anchors.json"
AT_THE_LINE_CELLS_PATH = "tests/simulation_quality/fixtures/at_the_line_cells.json"
COMBINED_NOTE = (
    "Grade anchors re-measured by the combined method (python -m tools.test_architecture.simq_reanchor --combined; never typed by hand): per run key and pillar, the mean of 8 "
    "runtime-seed offsets, else the value of 2 isolated, identical offset-0 audit_mode runs. A key re-anchored later with --only or --pillar follows that mode's rule. Policy: "
    "docs/plans/test_architecture/reference/baseline_change_policy.md; the record of each re-anchor (SHA, run ids, owner ruling, before/after table) is under "
    "agent-working/stored_artifacts/. See docs/simulation_quality/quality_scoring_contract.md §11.3."
)
TABLE_COLUMNS = ("run_key", "pillar", "change", "basis", "seed_dependent", "before_status", "before_grade", "before_score", "after_status", "after_grade", "after_score",
                 "pct_change", "offset0_grade", "offset0_score", "n_ok", "mean", "sd", "min", "max", "tolerance", "tolerance_in_sd", "tolerance_covers_3sd", "grade_of_mean",
                 "per_offset_grades", "distinct_end_states", "note", "cause", "sha", "pair_run_id", "run_ids", "events_min", "events_max")
OVERALL_COLUMNS = ("run_key", "scored_before", "overall_before", "scored_after", "overall_after", "changed", "grade_measured")


def _require_sha(rows: Iterable[Mapping[str, Any]], sha: str) -> None:
    """Every row, pair and offset alike, carries the measured sha."""
    seen = {row.get("sha") for row in rows}
    if seen - {sha}:
        raise ra.ReanchorRefused(f"every row must carry sha {sha}; found {sorted(str(v) for v in seen - {sha})}")


def fixture_at_sha(sha: str) -> Dict[str, Any]:
    """The anchor fixture as committed at ``sha``."""
    done = subprocess.run(["git", "show", f"{sha}:{FIXTURE_PATH}"], cwd=ROOT, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise ra.ReanchorRefused(f"cannot read the fixture at {sha}: {done.stderr.strip()}")
    return json.loads(done.stdout)


def _require_fixture_of_sha(fixture: Mapping[str, Any], sha: str) -> None:
    committed = fixture_at_sha(sha)
    mine = {k: v for k, v in fixture.items() if not k.startswith("_")}
    theirs = {k: v for k, v in committed.items() if not k.startswith("_")}
    if mine != theirs:
        differing = sorted(k for k in set(mine) | set(theirs) if mine.get(k) != theirs.get(k))
        raise ra.ReanchorRefused(f"the fixture differs from the one committed at {sha} on {len(differing)} key(s), first {differing[:1]}: its moves would not be the measured ones")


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


def _at_the_line(
    run_key: str, pillar: str, values: List[Tuple[int, Any, Mapping[str, Any]]], paired: Any, pair_events: Any, thresholds: Mapping[str, float],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """The at_the_line anchor of a cell whose nine runs hold both ok and no-data."""
    from src.simulation_quality.quality_report import _assign_grade  # noqa: PLC0415  (the hub's own grading)

    samples = [paired] + [p for _, p, _ in values]
    floors = {p.min_events for p in samples if p.status == NO_DATA}
    counts = [pair_events] + [row["pillars"][pillar].get("events") for _, _, row in values]
    if len(floors) != 1 or not all(isinstance(c, int) for c in counts):
        raise ra.ReanchorRefused(f"{run_key}: {pillar} straddles the line but its runs give min_events {sorted(floors)} and event counts {counts}")
    scores = [p.score for _, p, _ in values if p.status == OK] or [paired.score]
    score = statistics.fmean(scores)
    anchor = {"status": AT_THE_LINE, "grade": _assign_grade(score, dict(thresholds)), "score": score, "min_events": floors.pop(),
              "events_min": min(counts), "events_max": max(counts)}
    note = ""
    if paired.status == OK and not compare_pillar(pillar, ra._anchor_pillar(run_key, pillar, anchor), paired).ok:
        anchor.update(grade=paired.grade, score=paired.score)
        note = "offset 0 fails the mean: its own value"
    ra._anchor_pillar(run_key, pillar, anchor)  # counts that contradict the statuses refuse here
    return anchor, {"basis": AT_THE_LINE, "seed_dependent": True, "note": note, "mean": score, "events_min": anchor["events_min"], "events_max": anchor["events_max"]}


def _rule(
    run_key: str, pillar: str, values: List[Tuple[int, Any, Mapping[str, Any]]], paired: Any, thresholds: Mapping[str, float], one_state: bool,
    pair_events: Any = None, listed: bool = False,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """``(anchor, table fields)`` of one (run key, pillar) under the one rule (module docstring)."""
    n_ok = sum(1 for _, p, _ in values if p.status == OK)
    fields: Dict[str, Any] = {"n_ok": n_ok, "per_offset_grades": "".join(p.grade if p.status == OK else "-" for _, p, _ in values), "offset0_grade": paired.grade,
                              "offset0_score": paired.score}
    straddles = {paired.status, *(p.status for _, p, _ in values)} == {OK, NO_DATA}
    if straddles and listed:
        anchor, at_line = _at_the_line(run_key, pillar, values, paired, pair_events, thresholds)
        return anchor, {**fields, **at_line}
    if n_ok == len(values):
        stats = _spread_stats(values, thresholds)
        fields.update(stats)
        anchor = {"grade": stats["grade_of_mean"], "score": stats["mean"]}
        if one_state:
            return ra._new_anchor(paired), {**fields, "basis": PAIR, "seed_dependent": False, "note": ONE_END_STATE}
        if stats["tolerance_covers_3sd"] and compare_pillar(pillar, ra._anchor_pillar(run_key, pillar, anchor), paired).ok:
            return anchor, {**fields, "basis": MEAN, "seed_dependent": False}
    floors = {p.min_events for _, p, _ in values} | {paired.min_events}
    if n_ok == 0 and paired.status == NO_DATA and len(floors) == 1:
        return ra._new_anchor(paired), {**fields, "basis": ALL_NO_DATA, "seed_dependent": False, "note": ONE_END_STATE if one_state else ""}
    return ra._new_anchor(paired), {**fields, "basis": PAIR, "seed_dependent": not one_state, "note": ONE_END_STATE if one_state else ""}


def load_rulings(path: Path) -> Dict[Tuple[str, str], str]:
    """``{(run_key, pillar): cause}`` from one tab-separated ruling table with a header; only rows ruled ``accepted`` give a cause."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    missing = {"run_key", "pillar", "ruling", "basis"} - set(head)
    if missing:
        raise ra.ReanchorRefused(f"{path}: rulings table lacks column(s) {sorted(missing)}")
    causes: Dict[Tuple[str, str], str] = {}
    for line in lines[1:]:
        if line.strip():
            row = dict(zip(head, line.split("\t")))
            if row["ruling"] == "accepted":
                commit = f" ({row['commit']})" if row.get("commit") else ""
                causes[(row["run_key"], row["pillar"])] = row["basis"] + commit
    return causes


def load_at_the_line_cells(path: Optional[Path] = None) -> frozenset:
    """The ``(run_key, pillar)`` cells the owner approved for at_the_line (a data file beside the fixture)."""
    cells = json.loads(Path(path or ROOT / AT_THE_LINE_CELLS_PATH).read_text(encoding="utf-8"))["cells"]
    return frozenset((run_key, pillar) for run_key, pillar in cells)


Ruling = Tuple[Mapping[Tuple[str, str], str], Mapping[str, Mapping[int, dict]]]  # (causes, the rows they were ruled on)


def _cause_of(run_key: str, pillar: str, paired: Any, rulings: Iterable[Ruling]) -> Tuple[str, str]:
    """``(cause, stale)``: the cause of a ruling whose ruled value the new offset-0 value still passes against; else ``stale`` names a ruling made on another value."""
    stale = ""
    for causes, ruled_rows in rulings:
        cause = causes.get((run_key, pillar))
        if not cause:
            continue
        data = ruled_rows.get(run_key, {}).get(1, {}).get("pillars", {}).get(pillar)
        if data is not None:
            ruled = ra._anchor_pillar(run_key, pillar, ra._new_anchor(ra._row_pillar(run_key, pillar, data)))
            if compare_pillar(pillar, ruled, paired).ok:
                return cause, ""
        stale = cause
    return "", stale


def _sides(before: Optional[Any], after: Any) -> Dict[str, Any]:
    out = {"after_status": after.status, "after_grade": after.grade, "after_score": after.score}
    if before is not None:
        out.update(before_status=before.status, before_grade=before.grade, before_score=before.score)
        if before.score and after.score is not None:
            out["pct_change"] = round(100.0 * (after.score - before.score) / abs(before.score), 1)
    return out


def _one_key(
    run_key: str, committed: Mapping[str, Any], pair: Mapping[int, dict], spread: Mapping[int, dict], thresholds: Mapping[str, float], rulings: List[Ruling],
    listed: frozenset = frozenset(),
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
        distinct = _distinct_end_states(run_key, values)
        anchor, fields = _rule(run_key, pillar, values, paired, thresholds, distinct == 1, audit[pillar].get("events"), (run_key, pillar) in listed)
        after = ra._anchor_pillar(run_key, pillar, anchor)
        before = ra._anchor_pillar(run_key, pillar, committed[pillar]) if pillar in committed else None
        cause = ""
        if after.status == AT_THE_LINE:  # also for a pillar the fixture does not hold yet: every at_the_line write carries its cause
            change, cause = AT_LINE, STRADDLES_CAUSE
        elif before is None:
            change = ADDED
        elif (compare_pillar(pillar, before, paired).ok and compare_pillar(pillar, before, after).ok
              and not (before.status == AT_THE_LINE and after.status == NO_DATA)):  # at the line accepts no-data, but losing the pillar in every run is a move
            change, cause = IN_BAND, IN_BAND_CAUSE
        else:
            cause, stale = _cause_of(run_key, pillar, paired, rulings)
            change = MOVED if cause else HELD_SINCE_RULING if stale else HELD
            cause = cause or (f"moved since ruling: {stale}" if stale else "")
        anchors[pillar] = dict(committed[pillar]) if change in (HELD, HELD_SINCE_RULING) else anchor
        lines.append({**fields, **_sides(before, after), "run_key": run_key, "pillar": pillar, "change": change, "cause": cause, "distinct_end_states": distinct,
                      "pair_run_id": pair[1].get("run_id"), "run_ids": ",".join(str(row.get("run_id")) for _, _, row in values)})
    return anchors, lines


def combined(
    fixture: Mapping[str, Any], pair_rows: Mapping[str, Mapping[int, dict]], spread_rows: Mapping[str, Mapping[int, dict]], thresholds: Mapping[str, float],
    rulings: List[Ruling], sha: str, at_the_line_cells: Iterable[Tuple[str, str]] = (),
) -> Tuple[Dict[str, Any], List[dict]]:
    """``(new fixture, table rows)``: every run key and every pillar under one rule. For a held row the table's ``after_*`` cells show what was NOT written."""
    keys = [k for k in fixture if not k.startswith("_")]
    unknown = sorted(set(spread_rows) - set(keys))
    if unknown:
        raise ra.ReanchorRefused(f"spread rows for key(s) the fixture does not hold: {unknown}")
    _require_sha((row for rows in (pair_rows, spread_rows) for runs in rows.values() for row in runs.values()), sha)
    _require_fixture_of_sha(fixture, sha)
    new = dict(fixture)
    table: List[dict] = []
    refused: List[str] = []
    for run_key in keys:
        try:
            new[run_key], lines = _one_key(run_key, fixture[run_key], pair_rows.get(run_key, {}), spread_rows.get(run_key, {}), thresholds, rulings, frozenset(at_the_line_cells))
        except ra.ReanchorRefused as exc:
            refused.append(str(exc))
            continue
        table.extend({**line, "sha": sha} for line in lines)
    if refused:
        raise ra.ReanchorRefused(f"{len(refused)} key(s) refused:\n" + "\n".join(refused))
    if table and all(line["distinct_end_states"] == 1 for line in table):
        raise ra.ReanchorRefused("no key's offsets reach more than one end state: the runtime seed did not work")
    if "_note" in new:
        new["_note"] = COMBINED_NOTE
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
                    "changed": before != after, "grade_measured": grade})
    return out


def tsv(columns: Tuple[str, ...], table: Iterable[Mapping[str, Any]]) -> str:
    def cell(value: Any) -> str:
        return "" if value is None else str(value)

    return "\t".join(columns) + "\n" + "".join("\t".join(cell(row.get(c)) for c in columns) + "\n" for row in table)
