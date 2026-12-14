"""Re-anchor ``grade_anchors.json`` from audit_mode proof runs, with an exclusion list and a provenance table.

TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE. The anchors are measured under ``audit_mode`` (a run that does not depend on host speed). Before an
anchor moves, each run key needs TWO isolated runs that are identical on every pillar (grade, normalized score, raw score, event count) and overall; a key whose
pair differs is never re-anchored (it is a determinism finding for rpg, not a value). A ``(run_key, pillar)`` row on the exclusion list keeps its committed
anchor (for example a FACTION=0 that rpg rules a regression the stale anchor had hidden; that row gets an rpg-owned known-red instead).

Input rows (``rows.jsonl``, one per run): ``{"key", "rep", "exit", "run_id", "audit_mode", "signals_zeroed", "pillars": {PILLAR: {"grade", "norm", "raw", "events"}},
"overall": [grade, score]}``, the shape ``simq_audit_rows`` writes. A pair is refused unless BOTH rows record ``audit_mode`` True and ``signals_zeroed`` True (copied from the
run manifest; a missing or null field is not recorded; a pinned-governor run is not an anchor run; there is no override: re-run under ``--audit-mode``). A pillar the scorer reports as no-data is ``{"status": "no-data", "grade": null, "norm": null, "events": n, "min_events": k}``
(TCK-20261013-SIMQ-NO-DATA-PILLAR-IN-GRADE-REGRESSION): it is written as the no-data anchor ``{"status": "no-data", "reason": "below_min_events", "min_events": k}``, a
change of status (ok to no-data or back) is always a moved row, and the pair-identity check compares status and ``min_events`` with everything else. A pillar that is
neither a letter and a number nor a well-formed no-data pillar refuses the re-anchor. Output: the new fixture (same layout as the committed one: ``indent=2`` and a final newline, metadata keys first and untouched,
run keys and pillars in their existing order) and a provenance table with one line per (run_key, pillar)::

    run_key  pillar  committed_grade  committed_score  audit_grade  audit_score  in_band_before  in_band_after  moved  excluded  committed_status  audit_status

``in_band_before`` is the committed anchor's own check applied to the audit value (grade within the band and score within the tolerance, including the
per-(run_key, pillar) overrides in ``test_grade_regression``); ``in_band_after`` is the same check against the new anchor (true unless the row is excluded);
``moved`` is ``not in_band_before`` (the four-way comparison of ``simq_pillar_compare``, so a status change is moved). A no-data pillar has an empty grade and score cell.

CLI::

    python -m tools.test_architecture.simq_reanchor --rows rows.jsonl --fixture grade_anchors.json --out new.json --table table.tsv [--exclude exclude.tsv] [--prior-rows earlier_rows.jsonl] [--only run_key ...]

``exclude.tsv`` has one ``run_key<TAB>pillar`` per line (``#`` comments allowed). Exit 2 when a key is missing, incomplete or not identical (nothing written).

Partial re-anchor (``--only <run_key>``, repeatable; TCK-20261123-SIMQ-REANCHOR-ONLY-KEY-MODE-FOR-A-PARTIAL-RE-ANCHOR): only the named keys are re-anchored, each from the full
pair of audit_mode runs (two isolated runs, identical, no override). Every key not named is copied from the committed fixture byte-for-byte, needs no rows and appears in no
table row. Rows for unnamed keys are not read. A name that is not a run key is refused, and so is an exclusion on an unnamed key (exit 2, nothing written); ``--exclude``,
``--prior-rows``, ``--score-overrides`` and ``--ruling-table`` apply to the named keys only. Splicing earlier rows in for the other keys is not a partial re-anchor: it mixes shas in
one provenance table. The PR that commits a partial re-anchor names the sha the named keys were measured on (and that it was a git archive of a branch commit, when so) and the moved rows.

Spread mode (TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN): ``--spread-rows rows.jsonl --pillar RUN_KEY:PILLAR ...`` sets the named
(run key, pillar) anchors to the mean of the 8 runtime-seed offsets (k = 1..8) of the single-trial spread kit, with the grade read off the MEAN under the hub's own thresholds.
It refuses anything short of 8 completed audit_mode runs with an ok pillar (nothing written, exit 2); every other pillar and key is copied untouched; the table (one row per
target) records n, mean, sd, min, max, the tolerance the test applies, whether it covers 3 sd, whether the grade moved, the per-offset grades and the run ids.

Combined mode (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL): ``--combined --sha SHA --rows pair_rows.jsonl --spread-rows offsets.jsonl
--ruling table.tsv ruled_rows.jsonl ...`` applies one rule to every pillar of every run key. Its rule, refusals and held rows are in ``simq_combined_reanchor``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Set, Tuple

from src.observability.reporting.run_determinism import NonAuditRunError, require_host_independent_runs
from tools.test_architecture.simq_pillar_compare import (  # noqa: E402  (one reading of a pillar and one comparison, shared with the regression tests)
    AT_THE_LINE, BELOW_MIN_EVENTS, GRADE_ORDER, NO_DATA, OK, SCORE_ABS_FLOOR, SCORE_REL_PCT, Pillar, PillarContractError, at_the_line_entries, at_the_line_line,
    compare_pillar, parse_anchor, parse_row_pillar, within_band, within_score,
)


class ReanchorRefused(ValueError):
    """The proof rows can not re-anchor; the message names the run key and the rule."""


def load_rows(path: Path) -> Dict[str, Dict[int, dict]]:
    by_key: Dict[str, Dict[int, dict]] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            by_key.setdefault(row["key"], {})[row["rep"]] = row
    return by_key


def load_exclusions(path: Optional[Path]) -> Set[Tuple[str, str]]:
    if path is None:
        return set()
    out: Set[Tuple[str, str]] = set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            run_key, pillar = line.split("\t")[:2]
            out.add((run_key, pillar))
    return out


def _require_audit_run(run_key: str, label: str, row: Mapping[str, Any]) -> None:
    """One run row must be a completed audit_mode, host-independent run (``label`` is ``run 1``, ``run k3``...), else :class:`ReanchorRefused`."""
    # An anchor is an audit_mode contract (#531): the run must RECORD audit_mode True, copied from the run manifest. A pinned-governor run is host-independent but not
    # an anchor run; an older row with no field is not recorded. No switch skips this (TCK-20261014-SIMQ-COMPARE-TOOLS-REFUSE-RUNS-NOT-RECORDED-HOST-INDEPENDENT).
    if row.get("audit_mode") is not True:
        raise ReanchorRefused(
            f"{run_key}: {label} (run id {row.get('run_id')}) is not recorded as audit_mode (audit_mode={row.get('audit_mode')!r}); "
            "an anchor is measured under audit_mode: re-run it with calibrate_simq --audit-mode"
        )
    try:
        require_host_independent_runs({f"{run_key} {label} ({row.get('run_id')})": {"signals_zeroed": row.get("signals_zeroed")}})
    except NonAuditRunError as exc:
        raise ReanchorRefused(f"{run_key}: {exc}; re-run it with calibrate_simq --audit-mode") from exc
    if row.get("exit") != 0 or not row.get("pillars"):
        raise ReanchorRefused(f"{run_key}: {label} did not complete (exit {row.get('exit')}); no report to anchor on")


def audit_values(run_key: str, runs: Mapping[int, dict]) -> Dict[str, dict]:
    """The pillar values of ``run_key`` when two isolated runs are complete and identical, else :class:`ReanchorRefused`."""
    a, b = runs.get(1), runs.get(2)
    if not a or not b:
        raise ReanchorRefused(f"{run_key}: needs 2 isolated audit_mode runs, has {sorted(runs)}")
    for rep, row in ((1, a), (2, b)):
        _require_audit_run(run_key, f"run {rep}", row)
    if a["pillars"] != b["pillars"] or a.get("overall") != b.get("overall"):
        differing = sorted(p for p in a["pillars"] if a["pillars"][p] != b["pillars"].get(p))
        raise ReanchorRefused(f"{run_key}: the two audit_mode runs are NOT identical (pillars {differing or 'overall'}); a determinism finding, not an anchor")
    return a["pillars"]


def _row_pillar(run_key: str, pillar: str, data: Mapping[str, Any]) -> Pillar:
    try:
        return parse_row_pillar(f"{run_key}/{pillar}", data)
    except PillarContractError as exc:
        raise ReanchorRefused(f"{run_key}: the audit_mode pillar is neither a graded nor a well-formed no-data pillar: {exc}") from exc


def _anchor_pillar(run_key: str, pillar: str, data: Mapping[str, Any]) -> Pillar:
    try:
        return parse_anchor(f"{run_key}/{pillar}", data)
    except PillarContractError as exc:
        raise ReanchorRefused(f"{run_key}: the committed anchor is malformed: {exc}") from exc


def _new_anchor(actual: Pillar) -> Dict[str, Any]:
    """The anchor an audit value writes: ``{grade, score}`` for an ok pillar, the no-data shape otherwise (never a grade or score on a no-data pillar)."""
    if actual.status == NO_DATA:
        return {"status": NO_DATA, "reason": BELOW_MIN_EVENTS, "min_events": actual.min_events}
    return {"grade": actual.grade, "score": actual.score}


def _identity(p: Pillar) -> tuple:
    return (p.status, p.grade, p.score, p.min_events)


def reanchor(
    fixture: Mapping[str, Any],
    rows: Mapping[str, Mapping[int, dict]],
    excluded: Iterable[Tuple[str, str]] = (),
    score_overrides: Optional[Mapping[Tuple[str, str], float]] = None,
    band_overrides: Optional[Mapping[Tuple[str, str], int]] = None,
    prior_rows: Optional[Mapping[str, Mapping[int, dict]]] = None,
    only: Optional[Iterable[str]] = None,
) -> Tuple[Dict[str, Any], List[dict]]:
    """``(new fixture, provenance rows)``. Every run key of the fixture must have an identical pair; excluded rows keep their committed anchor.

    ``only`` (a partial re-anchor, ``--only <run_key>``) names the run keys this run re-anchors: each still needs the full identical audit_mode pair, and every other key is
    copied from the committed fixture unchanged, needs no rows and has no table row. A name that is not a run key of the fixture is refused, and so is an exclusion on a key
    that is not named (it is not part of this run). Without ``only`` every run key is re-anchored.

    ``prior_rows`` (an earlier measurement, for example the one an owner ruled on before the code moved again) adds ``prior_grade``, ``prior_score``,
    ``grade_changed`` and ``changed_since_ruling`` to every table row, so a value that differs from what was ruled can be put back to the owner (rule 5)."""
    excluded = set(excluded)
    named = None if only is None else set(only)
    if named is not None:
        not_keys = sorted(k for k in named if k.startswith("_") or k not in fixture)
        if not_keys:
            raise ReanchorRefused(f"--only names run key(s) not in the fixture: {not_keys}")
        unnamed = sorted(f"{k}:{p}" for k, p in excluded if k in fixture and k not in named)
        if unnamed:
            raise ReanchorRefused(f"exclusion(s) on run key(s) not named by --only (not part of this run): {unnamed}")
    score_overrides, band_overrides = score_overrides or {}, band_overrides or {}
    new: Dict[str, Any] = {}
    table: List[dict] = []
    for run_key, pillars in fixture.items():
        if run_key.startswith("_"):
            new[run_key] = pillars
            continue
        if named is not None and run_key not in named:
            new[run_key] = pillars  # a partial re-anchor: the committed anchors of a key it does not name are kept as they are
            continue
        audit = audit_values(run_key, rows.get(run_key, {}))
        prior = audit_values(run_key, prior_rows.get(run_key, {})) if prior_rows is not None else None
        new[run_key] = {}
        anchored: Dict[str, Pillar] = {}
        measured: Dict[str, Pillar] = {}
        for pillar, anchor in pillars.items():
            actual_raw = audit.get(pillar)
            if actual_raw is None:
                raise ReanchorRefused(f"{run_key}: the audit_mode runs have no {pillar} pillar to anchor on")
            actual = _row_pillar(run_key, pillar, actual_raw)
            committed = _anchor_pillar(run_key, pillar, anchor)
            floor = score_overrides.get((run_key, pillar), SCORE_ABS_FLOOR)
            before = compare_pillar(pillar, committed, actual, band=band_overrides.get((run_key, pillar), 1), abs_floor=floor).ok
            skip = (run_key, pillar) in excluded
            anchored[pillar], measured[pillar] = committed, actual
            keep = committed.status == AT_THE_LINE  # two identical runs cannot show a range of event counts: the anchor stays, or the run is refused
            if keep and not skip and not before:
                raise ReanchorRefused(f"{run_key}: {pillar} is anchored at_the_line and the audit_mode pair fails it; only the combined re-anchor can re-measure it")
            new[run_key][pillar] = dict(anchor) if skip or keep else _new_anchor(actual)
            extra = {}
            if prior is not None:
                before_raw = prior.get(pillar)
                if before_raw is None:
                    raise ReanchorRefused(f"{run_key}: the prior measurement has no {pillar} pillar")
                before_value = _row_pillar(run_key, pillar, before_raw)
                extra = {"prior_grade": before_value.grade, "prior_score": before_value.score, "prior_status": before_value.status,
                         "grade_changed": before_value.grade != actual.grade,
                         "changed_since_ruling": _identity(before_value) != _identity(actual)}
            table.append({
                **extra, "run_key": run_key, "pillar": pillar, "committed_grade": committed.grade, "committed_score": committed.score,
                "audit_grade": actual.grade, "audit_score": actual.score, "in_band_before": before,
                "in_band_after": before if skip else True, "moved": not before, "excluded": skip,
                "committed_status": committed.status, "audit_status": actual.status, "committed_min_events": committed.min_events, "audit_min_events": actual.min_events,
            })
        print(at_the_line_line(run_key, at_the_line_entries(anchored, measured)))
    unknown = sorted(f"{k}:{p}" for k, p in excluded if k not in fixture or p not in fixture[k])
    if unknown:
        raise ReanchorRefused(f"exclusion(s) not in the fixture: {unknown}")
    return new, table


SPREAD_OFFSETS = tuple(range(1, 9))  # the 8 runtime-seed offsets (anchor seed + k) of the single-trial spread kit
DEFAULT_THRESHOLDS = Path("config/simulation_quality/grade_thresholds.yaml")


def load_spread_rows(path: Path) -> Dict[str, Dict[int, dict]]:
    """``rows.jsonl`` of the spread kit: ``{run_key: {k: row}}``. A repeated (key, k) is refused (one measurement per offset)."""
    by_key: Dict[str, Dict[int, dict]] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            slot = by_key.setdefault(row["key"], {})
            if row.get("k") in slot:
                raise ReanchorRefused(f"{row['key']}: offset k={row.get('k')} appears twice in the spread rows")
            slot[row.get("k")] = row
    return by_key


def load_thresholds(path: Path = DEFAULT_THRESHOLDS) -> Dict[str, float]:
    import yaml

    return {str(k): float(v) for k, v in yaml.safe_load(Path(path).read_text(encoding="utf-8")).items()}


def spread_scores(run_key: str, pillar: str, runs: Mapping[int, dict]) -> List[Tuple[int, str, float, str]]:
    """``[(k, grade, norm, run_id)]`` for the 8 offsets of one pillar; anything short of 8 completed audit_mode runs with an ok pillar is refused."""
    if sorted(k for k in runs if k is not None) != list(SPREAD_OFFSETS) or None in runs:
        raise ReanchorRefused(f"{run_key}: a spread needs exactly the offsets {list(SPREAD_OFFSETS)}, has {sorted(str(k) for k in runs)}")
    out = []
    for k in SPREAD_OFFSETS:
        row = runs[k]
        _require_audit_run(run_key, f"offset k={k}", row)
        data = row["pillars"].get(pillar)
        if data is None:
            raise ReanchorRefused(f"{run_key}: offset k={k} has no {pillar} pillar")
        value = _row_pillar(run_key, pillar, data)
        if value.status != OK:
            raise ReanchorRefused(f"{run_key}: offset k={k} {pillar} is {value.status}, not a scored pillar; a mean needs 8 ok values")
        out.append((k, value.grade, value.score, row.get("run_id")))
    return out


def reanchor_spread(
    fixture: Mapping[str, Any], rows: Mapping[str, Mapping[int, dict]], targets: Iterable[Tuple[str, str]], thresholds: Mapping[str, float],
) -> Tuple[Dict[str, Any], List[dict]]:
    """``(new fixture, provenance rows)`` with the named ``(run_key, pillar)`` anchors set to the 8-offset mean.

    The score is the mean of the 8 ``norm`` values and the grade is the grade OF THE MEAN under ``thresholds`` (the quality hub's own ``_assign_grade``, never one of the
    per-run grades). Every other pillar and key, and the metadata keys, are copied untouched. A target the fixture does not hold, a committed anchor that is no-data
    and any set short of 8 completed audit_mode runs with an ok pillar are refused (nothing is written). Each table row carries the spread (n, mean, sd, min, max), the
    tolerance the test applies (``max(abs floor, rel pct of the mean)``), whether it covers 3 sd, the grade of the mean, whether that grade differs from the committed
    one, and the per-offset grades and run ids."""
    import statistics

    from src.simulation_quality.quality_report import _assign_grade

    targets = list(targets)
    if not targets or len(set(targets)) != len(targets):
        raise ReanchorRefused("--pillar needs at least one RUN_KEY:PILLAR, each once")
    new = {k: (dict(v) if isinstance(v, dict) else v) for k, v in fixture.items()}
    table: List[dict] = []
    for run_key, pillar in targets:
        if run_key.startswith("_") or run_key not in fixture or pillar not in fixture[run_key]:
            raise ReanchorRefused(f"--pillar {run_key}:{pillar} is not in the fixture")
        committed = _anchor_pillar(run_key, pillar, fixture[run_key][pillar])
        if committed.status != OK:
            raise ReanchorRefused(f"{run_key}:{pillar}: the committed anchor is {committed.status}; a spread mean re-anchors a scored pillar only")
        values = spread_scores(run_key, pillar, rows.get(run_key, {}))
        scores = [v[2] for v in values]
        mean, sd = statistics.fmean(scores), statistics.stdev(scores)
        grade = _assign_grade(mean, dict(thresholds))
        tolerance = max(SCORE_ABS_FLOOR, SCORE_REL_PCT * abs(mean))
        new[run_key][pillar] = {"grade": grade, "score": mean}
        table.append({
            "run_key": run_key, "pillar": pillar, "committed_grade": committed.grade, "committed_score": committed.score, "n": len(scores), "mean": mean, "sd": sd,
            "min": min(scores), "max": max(scores), "tolerance": tolerance, "tolerance_in_sd": (tolerance / sd) if sd else float("inf"),
            "tolerance_covers_3sd": tolerance >= 3 * sd, "grade_of_mean": grade, "grade_changed": grade != committed.grade,
            "per_offset_grades": "".join(v[1] for v in values), "run_ids": ",".join(str(v[3]) for v in values),
        })
    return new, table


SPREAD_COLUMNS = ("run_key", "pillar", "committed_grade", "committed_score", "n", "mean", "sd", "min", "max", "tolerance", "tolerance_in_sd", "tolerance_covers_3sd",
                  "grade_of_mean", "grade_changed", "per_offset_grades", "run_ids")


def spread_table_tsv(table: Iterable[Mapping[str, Any]]) -> str:
    return "\t".join(SPREAD_COLUMNS) + "\n" + "".join("\t".join(str(row[c]) for c in SPREAD_COLUMNS) + "\n" for row in table)


def dump_fixture(fixture: Mapping[str, Any]) -> str:
    return json.dumps(fixture, indent=2) + "\n"


def table_tsv(table: Iterable[Mapping[str, Any]]) -> str:
    table = list(table)
    cols = ["run_key", "pillar", "committed_grade", "committed_score"]
    if table and "prior_grade" in table[0]:
        cols += ["prior_grade", "prior_score"]
    cols += ["audit_grade", "audit_score"]
    if table and "prior_grade" in table[0]:
        cols += ["grade_changed", "changed_since_ruling"]
    cols += ["in_band_before", "in_band_after", "moved", "excluded", "committed_status"]
    if table and "prior_grade" in table[0]:
        cols += ["prior_status"]
    cols += ["audit_status"]
    return "\t".join(cols) + "\n" + "".join("\t".join("" if row.get(c) is None else str(row[c]) for c in cols) + "\n" for row in table)


GROUP_CHANGED = "#536, cause not isolated by measurement"
GROUP_UNCHANGED = "unchanged since the 2026-10-12 ruling"
GROUP_HELD = "held as a finding: kept at the committed anchor (excluded)"


def _same_value(a: tuple, b: tuple) -> bool:
    """Whether two ``(status, grade, score, min_events)`` readings are the same value; ``min_events`` counts only when both sides know it."""
    if a[:3] != b[:3]:
        return False
    return a[3] is None or b[3] is None or a[3] == b[3]


def _fmt(v: tuple) -> str:
    return f"no-data(min_events={v[3]})" if v[0] == NO_DATA and v[3] is not None else "no-data" if v[0] == NO_DATA else f"{v[1]}/{v[2]:.4g}"


def ruling_rows(table: Iterable[Mapping[str, Any]]) -> List[dict]:
    """The rows an owner rules on after the code moved again, grouped by value comparison only (never by pillar name or a guessed cause).

    Needs the ``prior_*`` columns (an earlier measurement the owner ruled on). A row whose post value differs from the prior (ruled) value is
    :data:`GROUP_CHANGED` (the code change that moved it is not isolated by measurement); an excluded row (held by the owner as a finding) is :data:`GROUP_HELD`; a row whose post value equals the prior one but differs from the
    committed anchor is :data:`GROUP_UNCHANGED` (already covered by the earlier ruling). A row equal to its committed anchor is not listed."""
    out: List[dict] = []
    for row in table:
        if row.get("committed_status") == AT_THE_LINE and not row.get("excluded"):
            continue  # kept as committed: nothing to rule on
        committed = (row.get("committed_status", OK), row["committed_grade"], row["committed_score"], row.get("committed_min_events"))
        before = (row.get("prior_status", OK), row["prior_grade"], row["prior_score"], None)
        after = (row.get("audit_status", OK), row["audit_grade"], row["audit_score"], row.get("audit_min_events"))
        if row.get("excluded"):
            group = GROUP_HELD
        elif not _same_value(before, after):
            group = GROUP_CHANGED
        elif not _same_value(after, committed):
            group = GROUP_UNCHANGED
        else:
            continue
        reference = before if group in (GROUP_CHANGED, GROUP_HELD) else committed
        if reference[0] != after[0]:
            direction = "to-no-data" if after[0] == NO_DATA else "from-no-data"  # a status transition is shown as one, never as a grade step
        else:
            step = GRADE_ORDER.index(after[1]) - GRADE_ORDER.index(reference[1]) if after[1] in GRADE_ORDER and reference[1] in GRADE_ORDER else 0
            direction = "up" if step > 0 or (step == 0 and (after[2] or 0) > (reference[2] or 0)) else "down"
        out.append({"run_key": row["run_key"], "pillar": row["pillar"], "committed": _fmt(committed), "pre_536": _fmt(before),
                    "post_536": _fmt(after), "direction": direction, "group": group})
    order = (GROUP_HELD, GROUP_CHANGED, GROUP_UNCHANGED)
    return sorted(out, key=lambda r: (order.index(r["group"]), r["run_key"], r["pillar"]))


def ruling_tsv(rows: Iterable[Mapping[str, Any]]) -> str:
    cols = ("run_key", "pillar", "committed", "pre_536", "post_536", "direction", "group")
    return "\t".join(cols) + "\n" + "".join("\t".join(str(r[c]) for c in cols) + "\n" for r in rows)


def _main_spread(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    if args.rows or args.only or args.exclude or args.prior_rows or args.score_overrides or args.ruling_table:
        parser.error("--spread-rows takes only --pillar, --thresholds, --fixture, --out and --table")
    if not args.pillar:
        parser.error("--spread-rows needs at least one --pillar RUN_KEY:PILLAR")
    targets = []
    for spec in args.pillar:
        run_key, sep, pillar = spec.partition(":")
        if not sep or not run_key or not pillar:
            parser.error(f"--pillar {spec!r} is not RUN_KEY:PILLAR")
        targets.append((run_key, pillar))
    try:
        new, table = reanchor_spread(json.loads(args.fixture.read_text(encoding="utf-8")), load_spread_rows(args.spread_rows), targets, load_thresholds(args.thresholds))
    except ReanchorRefused as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    args.out.write_text(dump_fixture(new), encoding="utf-8")
    args.table.write_text(spread_table_tsv(table), encoding="utf-8")
    print(f"wrote {args.out} ({len(table)} pillar rows to their 8-offset mean, {sum(1 for r in table if r['grade_changed'])} grade change(s), "
          f"{sum(1 for r in table if not r['tolerance_covers_3sd'])} row(s) whose tolerance does not cover 3 sd)")
    return 0


def _main_combined(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    from tools.test_architecture import simq_combined_reanchor as cr  # noqa: PLC0415  (it imports this module)

    if args.only or args.exclude or args.prior_rows or args.score_overrides or args.ruling_table or args.pillar or not (args.rows and args.spread_rows and args.sha):
        parser.error("--combined takes --sha, --rows, --spread-rows, --fixture, --out, --table and optionally --ruling (repeatable), --thresholds and --overall-table")
    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    try:
        pair_rows = load_rows(args.rows)
        rulings = [(cr.load_rulings(Path(table)), load_rows(Path(ruled))) for table, ruled in args.ruling or []]
        new, table = cr.combined(fixture, pair_rows, load_spread_rows(args.spread_rows), load_thresholds(args.thresholds), rulings, args.sha, cr.load_at_the_line_cells())
    except (ReanchorRefused, cr.ra.ReanchorRefused) as exc:  # under ``python -m`` this module is ``__main__``, so the imported copy's class differs
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    args.out.write_text(dump_fixture(new), encoding="utf-8")
    args.table.write_text(cr.tsv(cr.TABLE_COLUMNS, table), encoding="utf-8")
    if args.overall_table:
        args.overall_table.write_text(cr.tsv(cr.OVERALL_COLUMNS, cr.overall_presence(new, "SURVIVAL", pair_rows)), encoding="utf-8")
    changes = (cr.ADDED, cr.MOVED, cr.IN_BAND, cr.HELD, cr.HELD_SINCE_RULING, cr.AT_LINE)
    counts = {change: sum(1 for row in table if row["change"] == change) for change in changes}
    print(f"wrote {args.out} ({len(table)} rows: {counts}; {sum(1 for row in table if row['seed_dependent'])} seed-dependent)")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--combined", action="store_true", help="one rule for every pillar of every key, from --rows (offset-0 pairs) and --spread-rows (k=1..8); see simq_combined_reanchor")
    parser.add_argument("--ruling", action="append", nargs=2, metavar=("TABLE", "RULED_ROWS"), help="with --combined: a ruling table and the pair rows it was ruled on (repeatable)")
    parser.add_argument("--sha", help="with --combined (required): the sha both inputs were measured on; every row must carry it")
    parser.add_argument("--overall-table", type=Path, help="with --combined: per key, whether there is an overall grade without and with SURVIVAL")
    parser.add_argument("--rows", type=Path)
    parser.add_argument("--spread-rows", type=Path, help="rows.jsonl of the single-trial spread kit (8 offsets k=1..8 per key): re-anchor the --pillar rows to the 8-offset mean")
    parser.add_argument("--pillar", action="append", metavar="RUN_KEY:PILLAR", help="with --spread-rows: a (run key, pillar) anchor to set to its mean (repeatable); nothing else moves")
    parser.add_argument("--thresholds", type=Path, default=DEFAULT_THRESHOLDS, help="grade thresholds the grade of a mean is read from")
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--table", type=Path, required=True)
    parser.add_argument("--exclude", type=Path)
    parser.add_argument("--only", action="append", metavar="RUN_KEY", help="re-anchor only this run key (repeatable); every other key is kept byte-for-byte and needs no rows")
    parser.add_argument("--prior-rows", type=Path, help="rows.jsonl of an earlier measurement (the one an owner ruled on); adds the prior columns and the changed-since-ruling flags")
    parser.add_argument("--score-overrides", type=Path, help="JSON [[run_key, pillar, abs_floor], ...]: the COMMITTED per-row tolerance widenings, so in_band_before is judged the way the committed anchor was")
    parser.add_argument("--ruling-table", type=Path, help="write the table for the owner's ruling (needs --prior-rows): the rows the owner rules on, in two groups (changed since the ruling, unchanged since it)")
    args = parser.parse_args(argv)
    if args.combined:
        return _main_combined(parser, args)
    if args.spread_rows is not None:
        return _main_spread(parser, args)
    if args.rows is None:
        parser.error("--rows (or --spread-rows with --pillar) is required")
    if args.pillar:
        parser.error("--pillar needs --spread-rows")
    if args.ruling_table and not args.prior_rows:
        parser.error("--ruling-table needs --prior-rows")
    overrides = {(k, p): float(f) for k, p, f in json.loads(args.score_overrides.read_text(encoding="utf-8"))} if args.score_overrides else {}
    try:
        new, table = reanchor(
            json.loads(args.fixture.read_text(encoding="utf-8")), load_rows(args.rows), load_exclusions(args.exclude), overrides,
            {("urban_political_seed123_500t", "COGNITION"): 2}, load_rows(args.prior_rows) if args.prior_rows else None,
            only=args.only,
        )
    except ReanchorRefused as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    args.out.write_text(dump_fixture(new), encoding="utf-8")
    args.table.write_text(table_tsv(table), encoding="utf-8")
    if args.ruling_table:
        args.ruling_table.write_text(ruling_tsv(ruling_rows(table)), encoding="utf-8")
    moved = sum(1 for r in table if r["moved"])
    print(f"wrote {args.out} ({len(table)} pillar rows, {moved} moved, {sum(1 for r in table if r['excluded'])} excluded)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
