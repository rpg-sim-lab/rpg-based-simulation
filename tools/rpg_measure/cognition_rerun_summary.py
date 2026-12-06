"""Summary of the cognition re-run (TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK): per test, per arm, side by side.

Reads ``<out>/<TEST>_<arm>/corpus_tally.json`` (written by cognition_rerun_tally_spy.py) for TEST in SR500, SR1000, UP500 and arm in before, after.
Evidence only: it states the tests' own verdicts and values, and proposes no anchor. A missing or VOID arm is a labelled row, never a skipped one.

Usage: python cognition_rerun_summary.py <out dir> [--out report.md]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Optional

TESTS = ("SR500", "SR1000", "UP500")
ARMS = ("before", "after")
COUNTED_EVENT = "decision_divergence_detected"
COUNTED_TAGS = ("acted_against_top_danger", "subjective_divergence")


def load(out_dir: str, test: str, arm: str) -> Optional[dict]:
    """The arm's out json, or None when it is missing or unreadable."""
    path = os.path.join(out_dir, f"{test}_{arm}", "corpus_tally.json")
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def arm_status(doc: Optional[dict]) -> str:
    """OK when both controls passed, else VOID with the reason; MISSING when there is no out json."""
    if doc is None:
        return "MISSING"
    problems = list(doc.get("problems") or []) + list(doc.get("record_control_problems") or [])
    if doc.get("positive_control") != "PASS" or doc.get("record_control") != "PASS" or problems:
        return "VOID: " + "; ".join(problems or ["a control did not pass"])
    return "OK"


def cognition_row(test: str, arm: str, doc: Optional[dict]) -> str:
    """One table row: verdict, COGNITION against the anchor, the counted event and tags."""
    status = arm_status(doc)
    if doc is None:
        return f"| {test} | {arm} | {status} | | | | | | |"
    pillars = (doc.get("reports") or [{}])[0].get("pillars", {})
    cog = pillars.get("COGNITION", {})
    anchor = (doc.get("anchors") or {}).get("COGNITION", {})
    anchor_text = anchor.get("grade") or anchor.get("status") or "none"
    tags = (doc.get("tag_counts") or {}).get("COGNITION", {})
    value = f"{cog.get('grade')} / {cog.get('status')} norm={cog.get('normalized_score')} raw={cog.get('raw_score')} events={cog.get('event_count')}"
    counted = (doc.get("event_histogram") or {}).get(COUNTED_EVENT, 0)
    return (f"| {test} | {arm} | {status} | {doc.get('verdict')} | {value} | {anchor_text} | {counted} | "
            + " | ".join(str(tags.get(tag, 0)) for tag in COUNTED_TAGS) + " |")


def pillar_rows(test: str, arm: str, doc: Optional[dict]) -> list[str]:
    """Every pillar of the arm's report, with that tree's anchor for the pillar."""
    if doc is None:
        return [f"| {test} | {arm} | MISSING | | | |"]
    pillars = (doc.get("reports") or [{}])[0].get("pillars", {})
    anchors = doc.get("anchors") or {}
    rows = []
    for name in sorted(pillars):
        p, a = pillars[name], anchors.get(name, {})
        rows.append(f"| {test} | {arm} | {name} | {p.get('grade')} / {p.get('status')} | norm={p.get('normalized_score')} raw={p.get('raw_score')} events={p.get('event_count')} | "
                    f"{a.get('grade') or a.get('status') or 'none'} |")
    return rows


def report(out_dir: str) -> str:
    """The whole markdown report."""
    lines = ["# Cognition re-run: before 19043cc2b, after c6fb5ff10", "",
             "Evidence only: each verdict is the test's own (its tree's anchor, band and tolerance). No anchor is proposed here.", "",
             "## COGNITION", "",
             f"| test | arm | arm status | verdict | COGNITION (grade / status, values) | anchor | {COUNTED_EVENT} events | " + " | ".join(f"{t} tags" for t in COUNTED_TAGS) + " |",
             "|---|---|---|---|---|---|---|---|---|"]
    docs = {(t, a): load(out_dir, t, a) for t in TESTS for a in ARMS}
    lines += [cognition_row(t, a, docs[(t, a)]) for t in TESTS for a in ARMS]
    lines += ["", "## Verdict detail", ""]
    for (t, a), doc in docs.items():
        if doc is not None and doc.get("verdict") != "PASS":
            lines.append(f"- {t} {a}: {str(doc.get('verdict_detail', ''))[:600]}")
    lines += ["", "## All pillars", "", "| test | arm | pillar | grade / status | values | anchor |", "|---|---|---|---|---|---|"]
    for t in TESTS:
        for a in ARMS:
            lines += pillar_rows(t, a, docs[(t, a)])
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    """Write the report; exit 0 even when arms are VOID or missing (they are labelled rows)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("out_dir")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    text = report(args.out_dir)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
