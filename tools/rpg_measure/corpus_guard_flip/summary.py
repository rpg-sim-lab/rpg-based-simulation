"""The flip table: key x pillar x arm (live value / anchor / band / PASS-FAIL), the two questions, and the CI comparison. Reads a finished ``out`` dir; writes ``summary.md`` and ``summary.json``.

Q1. Does any verdict or value differ between the two b18564299 arms (C1, C2: the same commit), and between commits?
Q2. Does CI run 49472608145 (b18564299) agree with C1 and C2? Verdicts and every value CI printed (a score is compared at the precision CI printed it).
A VOID cell has no verdict and no values; it is listed as VOID with its reason and never counted as a FAIL.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cells  # noqa: E402

PILLARS = ("COGNITION", "COMBAT", "PROGRESSION", "NARRATIVE", "SOCIAL", "ECONOMY", "WORLD")
REL_PCT_DEFAULT = 0.20


def load_cells(out: Path) -> Dict[str, Dict[str, Any]]:
    """Every cell.json of an out dir with its capture records."""
    found: Dict[str, Dict[str, Any]] = {}
    for p in sorted((out / "cells").glob("*/cell.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        cap = p.parent / "capture.jsonl"
        doc["capture"] = [json.loads(ln) for ln in cap.read_text(encoding="utf-8").splitlines() if ln.strip()] if cap.exists() else []
        found[doc["cell"]] = doc
    return found


def pillar_of(label: str) -> str:
    """The pillar name a guard's label ends in."""
    tokens = [t for t in label.replace(":", " ").split() if t in PILLARS]
    return tokens[-1] if tokens else label


def pillar_rows(cell: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Per pillar: the live grade, the live score (the mean over the trials the guard ran), the anchor, the band applied, the score tolerance, and each check's verdict."""
    bands = [r for r in cell["capture"] if r.get("kind") == "band"]
    scores = [r for r in cell["capture"] if r.get("kind") == "score"]
    out: Dict[str, Dict[str, Any]] = {}
    for b in bands:
        name = pillar_of(b["label"])
        row = out.setdefault(name, {"trials": 0, "grades": [], "live_scores": [], "anchor": b["anchor"], "band": b["band"], "band_ok": True, "band_message": None})
        row["trials"] += 1
        row["grades"].append(b["live"].get("grade"))
        row["live_scores"].append(b["live"].get("normalized_score"))
        if b["failure"] is not None:
            row["band_ok"], row["band_message"] = False, b["failure"].strip()
    for name, row in out.items():
        anchor_score = row["anchor"].get("score")
        mine = [s for s in scores if anchor_score is not None and s["anchor"] == anchor_score]
        row["score_checked"] = bool(mine)
        if mine:
            s = mine[0]
            row["mean_score"], row["score_ok"] = s["actual"], s["ok"]
            row["score_tolerance"] = max(s["abs_floor"], (s["rel_pct"] if s["rel_pct"] is not None else REL_PCT_DEFAULT) * abs(s["anchor"]))
        row["pass"] = row["band_ok"] and row.get("score_ok", True)
    return out


def fmt_row(r: Dict[str, Any]) -> str:
    """One table cell: live | anchor | band / tolerance | verdict."""
    a = r["anchor"]
    anchor = "no-data" if a.get("status") == "no-data" else f"{a.get('grade')}/{a.get('score'):.4f}" if a.get("score") is not None else str(a.get("status"))
    live_score = r.get("mean_score") if r.get("score_checked") else (r["live_scores"][0] if r["live_scores"] else None)
    live = f"{'/'.join(str(g) for g in r['grades'])}/{live_score:.4f}" if isinstance(live_score, (int, float)) else "/".join(str(g) for g in r["grades"])
    tol = f"{r['score_tolerance']:.4f}" if r.get("score_checked") else "-"
    return f"{live} | {anchor} | ±{r['band']} / {tol} | {'PASS' if r['pass'] else 'FAIL'}"


def compare(a: Dict[str, Any], b: Dict[str, Any]) -> List[str]:
    """Differences between two cells of one test: verdict first, then each pillar's grades, live score and pass."""
    if a["verdict"] == "VOID" or b["verdict"] == "VOID":
        return [f"not comparable: {a['cell']} {a['verdict']}, {b['cell']} {b['verdict']}"]
    diffs = [f"verdict {a['verdict']} != {b['verdict']}"] if a["verdict"] != b["verdict"] else []
    pa, pb = pillar_rows(a), pillar_rows(b)
    for name in sorted(set(pa) | set(pb)):
        x, y = pa.get(name), pb.get(name)
        if x is None or y is None:
            diffs.append(f"{name}: recorded in one cell only")
            continue
        for field in ("grades", "live_scores", "pass"):
            if x[field] != y[field]:
                diffs.append(f"{name} {field}: {x[field]} != {y[field]}")
    return diffs


def compare_or_missing(a: Optional[Dict[str, Any]], b: Optional[Dict[str, Any]]) -> List[str]:
    """``compare`` where both cells exist."""
    return compare(a, b) if a is not None and b is not None else ["a cell is missing"]


def ci_diffs(cell: Dict[str, Any], ci: Dict[str, Any]) -> List[str]:
    """Where a cell and the CI extract of the same test disagree."""
    if cell["verdict"] == "VOID":
        return [f"{cell['cell']} is VOID ({cell.get('void_reason')}): not comparable"]
    if ci.get("verdict") in (None, "ABSENT", "NO-SUMMARY"):
        return [f"CI has no verdict for this test ({ci.get('verdict')})"]
    diffs = [f"verdict: CI {ci['verdict']}, {cell['cell']} {cell['verdict']}"] if ci["verdict"] != cell["verdict"] else []
    rows = pillar_rows(cell)
    for m in ci.get("mean_score_failures", []):
        r = rows.get(m["pillar"])
        if r is None or r.get("mean_score") is None or round(r["mean_score"], 4) != round(m["mean_score"], 4):
            diffs.append(f"{m['pillar']} mean score: CI {m['mean_score']}, {cell['cell']} {None if r is None else r.get('mean_score')}")
    for d in ci.get("live_pillar_dicts", []):
        if all(r["live_scores"] != [d.get("normalized_score")] for r in rows.values()):
            diffs.append(f"live pillar CI printed (score {d.get('normalized_score')}) is in none of {cell['cell']}'s pillars")
    return diffs


def build(out: Path, ci: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The summary document: cells, Q1 and Q2."""
    found = load_cells(out)
    doc: Dict[str, Any] = {"cells": {}, "q1_same_commit": {}, "q1_between_commits": {}, "q2": {}, "missing": []}
    for arm, label in cells.all_cells():
        cid = cells.cell_id(arm, label)
        if cid not in found:
            doc["missing"].append(cid)
        else:
            c = found[cid]
            doc["cells"][cid] = {k: c.get(k) for k in ("verdict", "void_reason", "rc", "wall_s", "peak_rss_mb", "pytest_summary", "tree_ok")} | {"pillars": pillar_rows(c) if c["verdict"] != "VOID" else {}}
    for label, *_ in cells.TESTS:
        g = {arm: found.get(cells.cell_id(arm, label)) for arm, _sha in cells.ARMS}
        doc["q1_same_commit"][label] = compare_or_missing(g["C1_b18564299"], g["C2_b18564299"])
        doc["q1_between_commits"][label] = {f"{x} vs {y}": compare_or_missing(g[x], g[y]) for x, y in (("A_0d1171961", "B_8701f6b36"), ("B_8701f6b36", "C1_b18564299"), ("A_0d1171961", "C1_b18564299"))}
        if ci is not None:
            doc["q2"][label] = {arm: (ci_diffs(cell, ci["tests"][label]) if (cell := g[arm]) is not None else ["a cell is missing"]) for arm in ("C1_b18564299", "C2_b18564299")}
    return doc


def render_test(doc: Dict[str, Any], label: str, func: str, key: str) -> List[str]:
    """The table of one guard: one row per pillar per arm."""
    lines = [f"## {key} (`{func}`)", "", "| arm | verdict (rc, wall, peak) | pillar | live | anchor | band / tol | check |", "|---|---|---|---|---|---|---|"]
    for arm, _sha in cells.ARMS:
        c = doc["cells"].get(cells.cell_id(arm, label))
        if c is None:
            lines.append(f"| {arm} | MISSING | | | | | |")
        elif c["verdict"] == "VOID":
            lines.append(f"| {arm} | VOID: {c['void_reason']} (rc {c['rc']}, {c['wall_s']}s, {c['peak_rss_mb']} MB) | | | | | |")
        else:
            head = f"{c['verdict']} (rc {c['rc']}, {c['wall_s']}s, {c['peak_rss_mb']} MB)"
            rows = sorted(c["pillars"].items()) or [("(no pillar recorded)", None)]
            for i, (name, r) in enumerate(rows):
                lines.append(f"| {arm if i == 0 else ''} | {head if i == 0 else ''} | {name} | {fmt_row(r) if r else ' | | |'} |")
    return lines + [""]


def render_questions(doc: Dict[str, Any], ci: Optional[Dict[str, Any]]) -> List[str]:
    """Q1 (same commit, between commits) and Q2 (CI)."""
    lines = ["## Q1. Same commit (C1 vs C2), and between commits", ""]
    for label, *_ in cells.TESTS:
        same = doc["q1_same_commit"][label]
        lines.append(f"- {label}: C1 vs C2 " + ("identical (verdict, grades, scores, pass)" if not same else "DIFFERS: " + "; ".join(same)))
        for pair, d in doc["q1_between_commits"][label].items():
            lines.append(f"  - {pair}: " + ("identical" if not d else "differs: " + "; ".join(d)))
    lines += ["", "## Q2. CI run " + cells.CI_RUN + " (b18564299)", ""]
    if ci is None:
        return lines + ["No CI extract given (run ci_extract.py, then summary.py --ci)."]
    lines.append(f"CI head {ci.get('head_sha')}, run {ci.get('run_conclusion')}, job {ci.get('job_conclusion')}.")
    for label, *_ in cells.TESTS:
        lines.append(f"- {label}: CI {ci['tests'][label]['verdict']}; " + "; ".join(f"{arm}: " + ("matches" if not d else "MISMATCH " + " | ".join(d)) for arm, d in doc["q2"][label].items()))
    return lines


def render(doc: Dict[str, Any], ci: Optional[Dict[str, Any]]) -> str:
    """The summary as markdown."""
    lines = ["# Corpus-guard flip: key x pillar x arm", "", "Cell = live grade(s)/score | anchor grade/score | band / score tolerance | PASS-FAIL. A VOID cell is listed with its reason, never counted as FAIL.", ""]
    for label, func, key, _pillars in cells.TESTS:
        lines += render_test(doc, label, func, key)
    lines += render_questions(doc, ci)
    if doc["missing"]:
        lines += ["", "MISSING cells: " + ", ".join(doc["missing"])]
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    """Command line entry."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ci", type=Path)
    args = ap.parse_args(argv)
    ci = json.loads(args.ci.read_text(encoding="utf-8")) if args.ci and args.ci.exists() else None
    doc = build(args.out, ci)
    (args.out / "summary.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (args.out / "summary.md").write_text(render(doc, ci), encoding="utf-8")
    print(f"summary: {len(doc['cells'])} cells, {len(doc['missing'])} missing")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
