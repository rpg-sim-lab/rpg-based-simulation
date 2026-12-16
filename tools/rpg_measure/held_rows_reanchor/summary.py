"""Per-cell table of the held-rows re-anchor run, read from the sealed-to-be ``out/cells/*/cell.json``.

One line per (key, pillar) cell of interest: every held row, every Scope 4 guard cell and every #1139 cell (``cells.row_key_map``). Columns: the anchor, off0 (k0), k1..k8 min / median / max of the
normalized score, the grades, the event counts, ``at_the_line`` (the label only for the 11 cells of owner ruling #1093 7695079193), whether the cell straddles min_events over k0..k8, how many of the
nine runs are inside today's tolerance (grade +-1 and score within max(0.05, 20% of the anchor): the compare's rule), the proposed action, wall time and peak RSS. VOID cells are counted, never scored.
Proposed actions: the #1139 cells carry their ticket-fixed action; a straddle is ``AT_THE_LINE`` (one of the 11) or ``HELD-straddle`` (any other: no label); a cell with a VOID run is ``INCOMPLETE``;
no scored run is ``HOLD (no data)``; anything else is ``RE-ANCHOR`` (a proposal; moving a HOLD cell or re-anchoring a non-held guard needs an owner ask first).
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))

import cells  # noqa: E402

GRADE_ORDER = ("F", "D", "C", "B", "A", "S")
SCORE_ABS_FLOOR, SCORE_REL_PCT = 0.05, 0.20  # simq_pillar_compare's values


def within_band(actual: str, anchor: str, tolerance: int = 1) -> bool:
    return actual in GRADE_ORDER and anchor in GRADE_ORDER and abs(GRADE_ORDER.index(actual) - GRADE_ORDER.index(anchor)) <= tolerance


def within_score(actual: float, anchor: float) -> bool:
    return abs(actual - anchor) <= max(SCORE_ABS_FLOOR, SCORE_REL_PCT * abs(anchor))


def load_cells(out: Path) -> Dict[Tuple[str, int], Dict[str, Any]]:
    """Every cell.json under ``out/cells``, by (key, k)."""
    found: Dict[Tuple[str, int], Dict[str, Any]] = {}
    for path in sorted((out / "cells").glob("*/cell.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        found[(doc["key"], doc["k"])] = doc
    return found


def pillar_cell(doc: Optional[Mapping[str, Any]], pillar: str) -> Optional[Mapping[str, Any]]:
    """The pillar entry of an OK cell, else None."""
    if not doc or doc.get("verdict") != "OK" or not doc.get("row"):
        return None
    entry: Optional[Mapping[str, Any]] = doc["row"]["pillars"].get(pillar)
    return entry


def scored(entry: Optional[Mapping[str, Any]]) -> bool:
    return entry is not None and entry.get("grade") is not None and entry.get("norm") is not None


def has_data(entry: Optional[Mapping[str, Any]], fallbacks: Optional[List[str]] = None) -> bool:
    """ok vs no-data from the report's own ``status`` field (as simq_combined_reanchor does). Only when ``status`` is absent: events >= min_events (3 when the row does not say), and the
    use of that fallback is appended to ``fallbacks`` (counted in the summary)."""
    if entry is None:
        return False
    if entry.get("status") is not None:
        return bool(entry["status"] == "ok")
    if fallbacks is not None:
        fallbacks.append("status absent")
    return entry.get("events") is not None and entry["events"] >= entry.get("min_events", cells.MIN_EVENTS)


def in_band(entry: Optional[Mapping[str, Any]], anchor: Mapping[str, Any]) -> bool:
    if entry is None:
        return False
    if anchor.get("status") == "no-data":
        return entry.get("grade") is None
    return scored(entry) and within_band(entry["grade"], anchor["grade"]) and within_score(entry["norm"], anchor["score"])


def grade_char(entry: Optional[Mapping[str, Any]]) -> str:
    """The grade letter of a pillar entry, ``-`` for no entry or no grade."""
    return str(entry["grade"]) if entry is not None and entry.get("grade") else "-"


def event_count(entry: Optional[Mapping[str, Any]]) -> Optional[int]:
    """The event count of a pillar entry, None for no entry."""
    return None if entry is None else entry.get("events")


def spread(values: Sequence[float]) -> Dict[str, Optional[float]]:
    return {"min": min(values), "median": statistics.median(values), "max": max(values)} if values else {"min": None, "median": None, "max": None}


def one_cell(key: str, pillar: str, found: Mapping[Tuple[str, int], Mapping[str, Any]], anchors: Mapping[str, Any], line: Sequence[Tuple[str, str]], fixed: Optional[Tuple[str, str]], guarded: Sequence[str]) -> Dict[str, Any]:
    """The report line of one (key, pillar)."""
    anchor = anchors[key][pillar]
    docs = {k: found.get((key, k)) for k in cells.KS}
    entries: Dict[int, Optional[Mapping[str, Any]]] = {k: pillar_cell(d, pillar) for k, d in docs.items()}
    first = entries[0]
    void = sorted(k for k, d in docs.items() if d is not None and d.get("verdict") != "OK")
    missing = sorted(k for k, d in docs.items() if d is None)
    later = [e for k, e in entries.items() if k >= 1 and e is not None and scored(e)]
    present = [entries[k] for k in cells.KS if entries[k] is not None]
    fallbacks: List[str] = []
    data_flags = {has_data(e, fallbacks) for e in present}
    straddle = len(data_flags) == 2
    label = (key, pillar) in set(map(tuple, line))
    if fixed:
        action = f"{fixed[0]}-fixed ({fixed[1]})" if fixed[0] == "HOLD" else f"{fixed[0]} ({fixed[1]})"
    elif void or missing:
        action = "INCOMPLETE"
    elif straddle:
        action = "AT_THE_LINE" if label else "HELD-straddle"
    elif not later and not scored(first):
        action = "HOLD (no data)"
    else:
        action = "RE-ANCHOR"
    walls = [d["wall_s"] for d in docs.values() if d]
    return {
        "key": key, "pillar": pillar, "guarded": pillar in guarded, "anchor": "no-data" if anchor.get("status") == "no-data" else f"{anchor['grade']} {anchor['score']:.4f}",
        "off0": None if first is None else {"grade": first.get("grade"), "norm": first.get("norm"), "events": first.get("events")},
        "k1_8": spread([float(e["norm"]) for e in later]), "grades": "".join(grade_char(entries[k]) for k in cells.KS),
        "events": [event_count(entries[k]) for k in cells.KS], "at_the_line": "yes" if label and straddle else "no", "straddles_min_events": straddle,
        "n_scored": sum(1 for e in entries.values() if scored(e)), "status_fallbacks": len(fallbacks),
        "end_state_hashes": sorted({str(d["row"]["end_state_hash"]) for d in docs.values() if d and d.get("verdict") == "OK" and d.get("row") and d["row"].get("end_state_hash")}),
        "in_band_of_9": sum(1 for k in cells.KS if in_band(entries[k], anchor)), "void_k": void, "missing_k": missing, "proposed_action": action,
        "wall_s_median": statistics.median(walls) if walls else None, "wall_s_max": max(walls) if walls else None, "peak_rss_mb_max": max((d["peak_rss_mb"] for d in docs.values() if d), default=None),
    }


def guard_pass_counts(found: Mapping[Tuple[str, int], Mapping[str, Any]], anchors: Mapping[str, Any]) -> Dict[str, Any]:
    """Per guard: how many of k0..k8 would pass every pillar the guard asserts (information; the guard test itself runs in the ``tests`` stage)."""
    result = {}
    for label, test, key, pillars in cells.GUARDS:
        ok = [k for k in cells.KS if all(in_band(pillar_cell(found.get((key, k)), p), anchors[key][p]) for p in pillars)]
        result[label] = {"test": test, "key": key, "pillars": list(pillars), "k_all_guarded_in_band": ok, "count": len(ok), "of": len(cells.KS)}
    return result


def incomplete_dirs(out: Path) -> List[str]:
    """Cell dirs with no cell.json (an interrupted or harness-failed cell): never overwritten without a new GO."""
    return sorted(p.name for p in (out / "cells").glob("*") if p.is_dir() and not (p / "cell.json").exists())


def summarize(found: Mapping[Tuple[str, int], Mapping[str, Any]], held: Sequence[cells.Held], anchors: Mapping[str, Any], line: Sequence[Tuple[str, str]], incomplete: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    fixed = {(k, p): (a, why) for k, p, a, why in cells.H1139}
    guarded = {(key, p): True for _l, _t, key, pillars in cells.GUARDS for p in pillars}
    wanted: List[Tuple[str, str]] = []
    for item in [(h.key, h.pillar) for h in held] + [(key, p) for _l, _t, key, ps in cells.GUARDS for p in ps] + [(k, p) for k, p, _a, _w in cells.H1139]:
        if item not in wanted:
            wanted.append(item)
    lines = [one_cell(k, p, found, anchors, line, fixed.get((k, p)), [p] if guarded.get((k, p)) else []) for k, p in wanted]
    voids = sorted(d["cell"] for d in found.values() if d.get("verdict") != "OK")
    false_kill = sorted(d["cell"] for d in found.values() if d.get("verdict") != "OK" and d.get("rc") == 0 and "possible false positive" in str(d.get("void_reason")))
    hashes: Dict[str, set] = {}
    for d in found.values():
        if d.get("verdict") == "OK" and d.get("row") and d["row"].get("end_state_hash"):
            hashes.setdefault(d["key"], set()).add(d["row"]["end_state_hash"])
    return {"compress_failed": sorted({"cell": d["cell"], "reason": d.get("compress_reason")}["cell"] for d in found.values() if d.get("compress") == "failed" or (d.get("before_archive") or {}).get("compress") == "failed"),
            "possible_false_kill": [{"cell": c, "rc": found[(c.rsplit("__k", 1)[0], int(c.rsplit("__k", 1)[1]))]["rc"], "peak_rss_mb": found[(c.rsplit("__k", 1)[0], int(c.rsplit("__k", 1)[1]))]["peak_rss_mb"]} for c in false_kill],
            "distinct_end_state_hashes_per_key": {k: len(v) for k, v in sorted(hashes.items())}, "status_fallbacks_total": sum(c["status_fallbacks"] for c in lines),
            "incomplete_dirs": list(incomplete or []), "cells": lines, "guards": guard_pass_counts(found, anchors), "runs_found": len(found), "runs_ok": sum(1 for d in found.values() if d.get("verdict") == "OK"), "void_runs": voids,
            "actions": {a: sum(1 for c in lines if c["proposed_action"].split(" ")[0] == a) for a in sorted({c["proposed_action"].split(" ")[0] for c in lines})}}


def render(summary: Mapping[str, Any]) -> str:
    head = "key\tpillar\tguarded\tanchor\toff0\tn_scored\tk1-8 min\tk1-8 median\tk1-8 max\tgrades k0..k8\tevents k0..k8\tat_the_line\tstraddle\tin_band/9\tvoid_k\tproposed_action\twall_median_s\twall_max_s\tpeak_rss_mb"
    rows = [head]
    for c in summary["cells"]:
        off0 = "-" if c["off0"] is None else f"{c['off0']['grade']} {c['off0']['norm']} ev{c['off0']['events']}"
        s = c["k1_8"]
        fmt = lambda v: "-" if v is None else f"{v:.4f}"  # noqa: E731
        rows.append("\t".join(map(str, [c["key"], c["pillar"], "*" if c["guarded"] else "", c["anchor"], off0, c["n_scored"], fmt(s["min"]), fmt(s["median"]), fmt(s["max"]), c["grades"], ",".join("-" if e is None else str(e) for e in c["events"]),
                                        c["at_the_line"], c["straddles_min_events"], c["in_band_of_9"], c["void_k"] or "", c["proposed_action"], c["wall_s_median"], c["wall_s_max"], c["peak_rss_mb_max"]])))
    return "\n".join(rows)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--repo", required=True)
    args = ap.parse_args(argv)
    held, anchors, line = cells.load(args.repo)
    summary = summarize(load_cells(args.out), held, anchors, line, incomplete_dirs(args.out))
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    (args.out / "summary.tsv").write_text(render(summary) + "\n", encoding="utf-8")
    print(f"runs found {summary['runs_found']}, OK {summary['runs_ok']}, VOID {len(summary['void_runs'])}; proposed actions {summary['actions']}")
    print(f"VOID cells (never overwritten without a new GO): {summary['void_runs']}; dirs without cell.json: {summary['incomplete_dirs']}")
    print(f"possible false-positive kills (rc 0 with a memory marker; kept VOID): {summary['possible_false_kill']}; status-absent fallbacks used: {summary['status_fallbacks_total']}")
    print(f"cells that failed to compress or verify (raw copy kept; the cell keeps its own verdict): {len(summary['compress_failed'])} {summary['compress_failed']}")
    print(f"distinct end_state_hash per key: {summary['distinct_end_state_hashes_per_key']}")
    for label, g in summary["guards"].items():
        print(f"guard {label} ({g['key']} {','.join(g['pillars'])}): k with every guarded pillar in band {g['count']}/{g['of']} {g['k_all_guarded_in_band']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
