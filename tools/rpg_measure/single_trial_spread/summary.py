"""(``*`` marks a guarded pillar.) Summary of a spread run's rows.jsonl: per key and pillar, the spread over k against the anchor and today's tolerance.

Per (key, pillar): ``n`` runs, the grade seen per k, ``min/max/mean/sd`` of the normalized score over k (``sd`` is the sample sd, ``None`` for n < 2), the anchor grade and score,
the tolerance (grade +-1 step; score within max(0.05, 20% of the anchor), the ``simq_pillar_compare`` rule) and ``in_band``: how many k satisfy BOTH (the compare's pass is both).
A no-data pillar is counted per status (``no_data_k``) and has no score statistics.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

import keys as keyset

GRADE_ORDER = ("F", "D", "C", "B", "A", "S")
SCORE_ABS_FLOOR, SCORE_REL_PCT = 0.05, 0.20  # simq_pillar_compare's values (a kit test pins that they agree)


def within_band(actual: str, anchor: str, tolerance: int = 1) -> bool:
    return actual in GRADE_ORDER and anchor in GRADE_ORDER and abs(GRADE_ORDER.index(actual) - GRADE_ORDER.index(anchor)) <= tolerance


def within_score(actual: float, anchor: float) -> bool:
    return abs(actual - anchor) <= max(SCORE_ABS_FLOOR, SCORE_REL_PCT * abs(anchor))


def _stats(values: Sequence[float]) -> Dict[str, Optional[float]]:
    return {
        "min": min(values), "max": max(values), "mean": statistics.fmean(values), "sd": statistics.stdev(values) if len(values) > 1 else None,
    }


def _cell_in_band(cell: Optional[Mapping[str, Any]], anchor_pillar: Mapping[str, Any]) -> bool:
    if cell is None:
        return False
    if anchor_pillar.get("status") == "no-data":
        return cell.get("grade") is None
    return cell.get("grade") is not None and cell.get("norm") is not None and within_band(cell["grade"], anchor_pillar["grade"]) and within_score(cell["norm"], anchor_pillar["score"])


def summarize_key(key: str, rows: Sequence[Mapping[str, Any]], anchor: Mapping[str, Any]) -> Dict[str, Any]:
    """``anchor`` is the fixture's ``{PILLAR: {grade, score} | {status: no-data, ...}}`` for the key.

    ``guarded`` marks the pillars the key's corpus test asserts (``keys.GUARDED``); the others are information. ``guarded_k_in_band`` counts the k for which EVERY guarded pillar is in
    band, i.e. the k the corpus test would pass."""
    rows = [r for r in rows if r["key"] == key and r["exit"] == 0]
    guarded = keyset.GUARDED[key][1] if key in keyset.GUARDED else ()
    out: Dict[str, Any] = {"n": len(rows), "test": keyset.GUARDED[key][0] if key in keyset.GUARDED else None, "guarded": list(guarded), "pillars": {}}
    out["guarded_k_in_band"] = sum(1 for r in rows if all(_cell_in_band(r["pillars"].get(p), anchor[p]) for p in guarded)) if guarded else None
    for pillar, anchor_pillar in anchor.items():
        anchor_no_data = anchor_pillar.get("status") == "no-data"
        cells = [(r["k"], r["pillars"].get(pillar)) for r in rows if r["pillars"].get(pillar) is not None]
        scored = [(k, c) for k, c in cells if c.get("grade") is not None and c.get("norm") is not None]
        entry: Dict[str, Any] = {
            "guarded": pillar in guarded, "anchor_grade": anchor_pillar.get("grade"), "anchor_score": anchor_pillar.get("score"), "anchor_no_data": anchor_no_data,
            "no_data_k": [k for k, c in cells if c.get("grade") is None], "grades": {k: c["grade"] for k, c in scored},
        }
        if scored:
            entry.update(_stats([c["norm"] for _, c in scored]))
        if anchor_no_data:
            entry["in_band"] = sum(1 for _, c in cells if c.get("grade") is None)  # a no-data anchor holds when the live pillar is no-data too
        else:
            entry["in_band"] = sum(1 for _, c in scored if within_band(c["grade"], anchor_pillar["grade"]) and within_score(c["norm"], anchor_pillar["score"]))
        entry["of"] = len(cells)
        out["pillars"][pillar] = entry
    return out


def summarize(rows: Sequence[Mapping[str, Any]], fixture: Mapping[str, Any]) -> Dict[str, Any]:
    keys = sorted({r["key"] for r in rows})
    return {key: summarize_key(key, rows, fixture[key]) for key in keys}


def render(summary: Mapping[str, Any]) -> str:
    lines: List[str] = []
    for key, data in summary.items():
        lines.append(f"== {key} (n={data['n']}) guards {','.join(data['guarded']) or '-'}; k with every guarded pillar in band: {data['guarded_k_in_band']}/{data['n']}")
        for pillar, e in data["pillars"].items():
            spread = f"min {e['min']:.4f} max {e['max']:.4f} mean {e['mean']:.4f} sd {e['sd'] if e['sd'] is None else round(e['sd'], 4)}" if "min" in e else "no scored k"
            anchor = "no-data" if e["anchor_no_data"] else f"{e['anchor_grade']} {e['anchor_score']:.4f}"
            lines.append(f"  {'*' if e['guarded'] else ' '}{pillar:12s} anchor {anchor:14s} {spread}  grades {''.join(str(g) for g in e['grades'].values())}  no-data k={e['no_data_k']}  in-band {e['in_band']}/{e['of']}")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rows", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in args.rows.read_text(encoding="utf-8").splitlines() if line.strip()]
    summary = summarize(rows, json.loads(args.fixture.read_text(encoding="utf-8")))
    if args.json_out:
        args.json_out.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(render(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
