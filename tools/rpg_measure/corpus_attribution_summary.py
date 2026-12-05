"""Gates and the report of the GF123 / FE42 attribution read (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, Scope B).

Stdlib only. Every outcome is a labelled line and the exit code is 0 whatever it says (a FLAKY, WINDOW-WRONG or MISSING is a result, not a crash)::

    python -I corpus_attribution_summary.py gate0 <main1.json> <main2.json>      -> "GATE0 <test> DETERMINISTIC|FLAKY|MISSING ..."
    python -I corpus_attribution_summary.py gate1 <base.json> <red.json>        -> "GATE1 <test> WINDOW-OK|WINDOW-WRONG|MISSING ..."
    python -I corpus_attribution_summary.py report <out dir> [--out breakdown.md]

The report states what the numbers show and names no cause. The band/tolerance rule it applies to an anchor a commit did not itself use (±1 grade, then
|live - anchor| <= max(0.05, 20% of |anchor|), as tests/simulation_quality/test_grade_regression.py and simq_pillar_compare.py) is checked against the test's
own verdict on every arm's own anchor first; any disagreement is printed as RULE MISMATCH.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Optional

GRADES = ["F", "D", "C", "B", "A", "S"]
TEST_PILLARS = {"GF123": ("COMBAT", "NARRATIVE"), "FE42": ("NARRATIVE",)}
ARMS = (("main1", "19043cc2b run 1"), ("main2", "19043cc2b run 2"), ("base", "2df2a59a6 (last green)"), ("mid", "346c2dc78 (#955)"),
        ("red", "c505357b3 (first red, #963)"))
COMPARED = ("raw_score", "event_count", "normalized_score", "grade", "status", "last_event_tick", "tick")


def load(path: str) -> Optional[dict]:
    """One arm's out json, or None when the arm did not run or left no output."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def pillars(doc: dict) -> dict:
    """The arm's captured pillars (the single report of its single trial)."""
    return doc["reports"][0]["pillars"] if doc.get("reports") else {}


def gate0(a: Optional[dict], b: Optional[dict]) -> tuple[str, list[str]]:
    """DETERMINISTIC when the two main runs agree in verdict, every pillar's values and the event digest; else FLAKY naming what differed."""
    if a is None or b is None or a.get("positive_control") != "PASS" or b.get("positive_control") != "PASS":
        return "MISSING", ["a main run is missing or VOID"]
    diffs = [] if a["verdict"] == b["verdict"] else [f"verdict {a['verdict']} vs {b['verdict']}"]
    pa, pb = pillars(a), pillars(b)
    for name in sorted(set(pa) | set(pb)):
        for key in COMPARED:
            if pa.get(name, {}).get(key) != pb.get(name, {}).get(key):
                diffs.append(f"{name}.{key} {pa.get(name, {}).get(key)!r} vs {pb.get(name, {}).get(key)!r}")
    if a.get("event_digest") != b.get("event_digest"):
        diffs.append(f"event digest {str(a.get('event_digest'))[:16]} vs {str(b.get('event_digest'))[:16]}")
    return ("DETERMINISTIC" if not diffs else "FLAKY"), diffs


def gate1(base: Optional[dict], red: Optional[dict]) -> tuple[str, list[str]]:
    """WINDOW-OK when the test PASSES at the last green commit and FAILS at the first red one; else WINDOW-WRONG saying which end did not hold."""
    if base is None or red is None or base.get("positive_control") != "PASS" or red.get("positive_control") != "PASS":
        return "MISSING", ["a window arm is missing or VOID"]
    why = []
    if base["verdict"] != "PASS":
        why.append(f"2df2a59a6 gave {base['verdict']}, expected PASS")
    if red["verdict"] != "FAIL":
        why.append(f"c505357b3 gave {red['verdict']}, expected FAIL")
    return ("WINDOW-OK" if not why else "WINDOW-WRONG"), why


def first_bad(mid: Optional[dict]) -> str:
    """With two src commits in the window, the 346c2dc78 verdict decides: FAIL there names #955, PASS there names c505357b3 (#963)."""
    if mid is None or mid.get("positive_control") != "PASS":
        return "UNDECIDED (346c2dc78 arm missing or VOID)"
    return "346c2dc78 (#955)" if mid["verdict"] == "FAIL" else "c505357b3 (#963)"


def fits(live: dict, anchor: Optional[dict]) -> Optional[bool]:
    """The band then tolerance rule against one anchor (None when either side has no score)."""
    if not anchor or anchor.get("score") is None or live.get("normalized_score") is None:
        return None
    if abs(GRADES.index(live["grade"]) - GRADES.index(anchor["grade"])) > 1:
        return False
    return abs(live["normalized_score"] - anchor["score"]) <= max(0.05, 0.20 * abs(anchor["score"]))


def rule_check(doc: dict) -> Optional[str]:
    """The rule on the arm's own anchors must give the test's own verdict; a disagreement means the rule (or a reading of it) is wrong."""
    own = [fits(pillars(doc).get(p, {}), (doc.get("anchors") or {}).get(p)) for p in TEST_PILLARS[doc["test"]]]
    rule_verdict = "FAIL" if False in own else "PASS"
    return None if rule_verdict == doc["verdict"] else f"RULE MISMATCH: rule says {rule_verdict}, the test said {doc['verdict']}"


def arm_table(test: str, docs: dict) -> list[str]:
    """Every pillar of every arm: live value and grade, the arm's own anchor, and main's anchor (and, for a moved anchor, both)."""
    main_anchors = (docs.get("main1") or {}).get("anchors") or {}
    base_anchors = (docs.get("base") or {}).get("anchors") or {}
    lines = ["| arm | verdict | pillar | live score | live grade | own anchor | fits own | main's anchor | fits main's | 2df2a59a6's anchor | fits 2df2a59a6's |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for key, name in ARMS:
        doc = docs.get(key)
        if doc is None:
            lines.append(f"| {name} | not run | | | | | | | | | |")
            continue
        for pillar, live in sorted(pillars(doc).items()):
            mark = "**" if pillar in TEST_PILLARS[test] else ""
            own = (doc.get("anchors") or {}).get(pillar)
            lines.append(f"| {name} | {doc['verdict']} | {mark}{pillar}{mark} | {_num(live.get('normalized_score'))} | {live.get('grade')} | {_anc(own)} | "
                         f"{_yn(fits(live, own))} | {_anc(main_anchors.get(pillar))} | {_yn(fits(live, main_anchors.get(pillar)))} | "
                         f"{_anc(base_anchors.get(pillar))} | {_yn(fits(live, base_anchors.get(pillar)))} |")
    return lines


def _num(v: object) -> str:
    return "-" if v is None else f"{v:.6f}" if isinstance(v, float) else str(v)


def _anc(a: Optional[dict]) -> str:
    return "-" if not a else f"{a.get('grade')} {_num(a.get('score'))}" if a.get("score") is not None else str(a.get("status", "-"))


def _yn(v: Optional[bool]) -> str:
    return "-" if v is None else "yes" if v else "NO"


def test_section(test: str, out_dir: str) -> list[str]:
    """One test's section: the gates, the first bad commit, each arm's verdict and seal-relevant facts, the full pillar table."""
    docs = {key: load(os.path.join(out_dir, f"{test}_{key}", "corpus_tally.json")) for key, _ in ARMS}
    g0, d0 = gate0(docs["main1"], docs["main2"])
    g1, d1 = gate1(docs["base"], docs["red"])
    lines = [f"## {test}", "", f"- GATE0 {test} {g0}" + (f": {'; '.join(d0)}" if d0 else ""), f"- GATE1 {test} {g1}" + (f": {'; '.join(d1)}" if d1 else "")]
    lines.append(f"- FIRST-BAD {test} {first_bad(docs['mid']) if (g0, g1) == ('DETERMINISTIC', 'WINDOW-OK') else 'not reached (a gate stopped this test)'}")
    lines.append("- Determinism here is ONE fresh process per run. EXIT-CODE-2 in CI was \"fails and passes on the same sha\", with the tests sharing a process; "
                 "a single-process DETERMINISTIC narrows the cause and does not rule out a suite-order or host effect.")
    lines += ["", "| arm | verdict | positive control | event digest | elapsed s | test's assertion text |", "|---|---|---|---|---|---|"]
    for key, name in ARMS:
        doc = docs[key]
        if doc is None:
            lines.append(f"| {name} | not run | | | | |")
            continue
        mismatch = rule_check(doc) if doc.get("positive_control") == "PASS" and doc["verdict"] in ("PASS", "FAIL") else None
        text = " ".join(doc.get("verdict_detail", "").split())[:300]
        lines.append(f"| {name} | {doc['verdict']} | {doc['positive_control']} {doc.get('problems') or ''} | {str(doc.get('event_digest'))[:16]} | "
                     f"{doc.get('elapsed_s')} | {text}{' ' + mismatch if mismatch else ''} |")
    return lines + ["", "Every pillar per arm (the test's own pillars in bold):", ""] + arm_table(test, docs) + [""]


def main(argv: list[str]) -> int:
    """Gate or report; exit 0 always."""
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("gate0", "gate1", "report"))
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    if args.mode in ("gate0", "gate1"):
        a, b = (load(p) for p in args.paths[:2])
        test = (a or b or {}).get("test", "?")
        outcome, detail = (gate0 if args.mode == "gate0" else gate1)(a, b)
        print(f"{args.mode.upper()} {test} {outcome}" + (f": {'; '.join(detail)}" if detail else ""))
        return 0
    text = "\n".join(["# GF123 / FE42 attribution (Scope B)", ""] + test_section("GF123", args.paths[0]) + test_section("FE42", args.paths[0])) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
