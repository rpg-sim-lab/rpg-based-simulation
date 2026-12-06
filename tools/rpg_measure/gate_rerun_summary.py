"""Summary of the gate re-run (TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD): the corpus grade tests before and after the waystation.

Reads ``<out>/<LABEL>_<before|after>/corpus_tally.json`` (written by gate_rerun_spy.py) and ``<out>/POP_after/corpus_tally.json``. Before arms the r5 pass already
measured on a tree equal to the before sha are read from ``--reused <r5 out dir>`` (folders ``<LABEL>_T``, URB42 = ``URB42_T1``) and labelled as reused.
Evidence only: each verdict and value is the test's own, and no anchor is proposed. A missing or VOID arm is a labelled row, never a skipped one.

Usage: python gate_rerun_summary.py <out dir> [--reused <r5 out dir>] [--out report.md]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Optional

GRADE_LABELS = ("FE42", "GF123", "FE123", "URB42", "FLW123", "URB123", "FLW42", "FM42", "URB42K", "URB123C", "PROBE")
REUSED_DIRS = {"FE42": "FE42_T", "GF123": "GF123_T", "URB42": "URB42_T1", "FLW123": "FLW123_T", "URB123": "URB123_T"}


def load(path: str) -> Optional[dict]:
    """The arm's out json, or None when it is missing or unreadable."""
    try:
        with open(os.path.join(path, "corpus_tally.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        try:
            with open(path + ".json", encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return None


def arm_status(doc: Optional[dict]) -> str:
    """OK when the controls passed, else VOID with the reason; MISSING when there is no out json."""
    if doc is None:
        return "MISSING"
    problems = list(doc.get("problems") or [])
    if doc.get("positive_control") != "PASS" or problems:
        return "VOID: " + "; ".join(problems or ["a control did not pass"])
    return "OK"


def pillars(doc: Optional[dict]) -> dict:
    """The one report's pillars of a grade arm."""
    if not doc or not doc.get("reports"):
        return {}
    return doc["reports"][0].get("pillars", {})


def cell(p: Optional[dict]) -> str:
    """One pillar value: grade, normalized score, event count."""
    if not p:
        return "-"
    score = p.get("normalized_score")
    return f"{p.get('grade')} {score:.4g} (n={p.get('event_count')})" if isinstance(score, (int, float)) else f"{p.get('grade')} (n={p.get('event_count')})"


def anchor_text(doc: Optional[dict], pillar: str) -> str:
    """The tree's committed anchor of the pillar."""
    a = ((doc or {}).get("anchors") or {}).get(pillar) or {}
    return str(a.get("grade") or a.get("status") or "none")


def grade_table(label: str, before: Optional[dict], after: Optional[dict], reused: bool) -> list[str]:
    """Side-by-side pillars for one test: anchor, before, after, and whether the grade or the score moved."""
    names = sorted(set(pillars(before)) | set(pillars(after)))
    rows = [f"### {label}", "",
            f"- before: {arm_status(before)}{' (reused from r5)' if reused else ''}; test verdict {None if before is None else before.get('verdict')}",
            f"- after: {arm_status(after)}; test verdict {None if after is None else after.get('verdict')}"]
    for name, doc in (("before", before), ("after", after)):
        if doc is not None and doc.get("verdict") != "PASS":
            rows.append(f"- {name} verdict detail: {str(doc.get('verdict_detail', ''))[:500]}")
    rows += ["", "| pillar | anchor | before | after | grade moved |", "|---|---|---|---|---|"]
    for name in names:
        b, a = pillars(before).get(name), pillars(after).get(name)
        moved = "yes" if (b or {}).get("grade") != (a or {}).get("grade") else "no"
        rows.append(f"| {name} | {anchor_text(after or before, name)} | {cell(b)} | {cell(a)} | {moved} |")
    return rows + [""]


def pop_section(doc: Optional[dict]) -> list[str]:
    """The population test: floors only, per-trial margins, no delta."""
    rows = ["## Population test (floors only, not a delta)", ""]
    if doc is None:
        return rows + ["- POP after: MISSING", ""]
    rows += [f"- POP after: {arm_status(doc)}; the test's own verdict {doc.get('verdict')}; elapsed {doc.get('elapsed_s')} s; kernels built {doc.get('hooks', {}).get('kernels_built')}",
             f"- in-test constants: {doc.get('in_test_constants')}"]
    if doc.get("verdict") != "PASS":
        rows.append(f"- verdict detail: {str(doc.get('verdict_detail', ''))[:600]}")
    m = doc.get("margins") or {}
    rows += ["", "| trial | starting | ticks run | alive by checkpoint | margin vs 60% floor at 100/300/500/700/800 |", "|---|---|---|---|---|"]
    for i, t in enumerate(doc.get("trials") or []):
        early = (m.get("per_trial_early") or [])[i] if i < len(m.get("per_trial_early") or []) else {}
        rows.append(f"| {i} | {t.get('starting')} | {t.get('ticks_run')} | {t.get('alive')} | {early} |")
    rows += ["", f"- tick 900, mean across trials: {m.get('tick_900')}", f"- tick 1000, mean across trials: {m.get('tick_1000')}", f"- fewest alive at tick 1000 (extinction check needs >= 1): {m.get('min_alive_1000')}", ""]
    return rows


def report(out_dir: str, reused_dir: Optional[str]) -> str:
    """The whole markdown report."""
    lines = ["# Gate re-run: the 11 grade tests after the waystation, before arms measured or reused, and the population floors", "",
             "Evidence only: each verdict is the test's own (its tree's anchors, band and tolerance). No anchor is proposed here.", "", "## Grade tests", ""]
    for label in GRADE_LABELS:
        after = load(os.path.join(out_dir, f"{label}_after"))
        before_own = load(os.path.join(out_dir, f"{label}_before"))
        reused = before_own is None and reused_dir is not None and label in REUSED_DIRS
        before = load(os.path.join(reused_dir, REUSED_DIRS[label])) if reused else before_own
        lines += grade_table(label, before, after, reused)
    lines += pop_section(load(os.path.join(out_dir, "POP_after")))
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    """Write the report; exit 0 even when arms are VOID or missing (they are labelled rows)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("out_dir")
    parser.add_argument("--reused", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    text = report(args.out_dir, args.reused)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
