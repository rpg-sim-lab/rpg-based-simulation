"""Report of the items 3+4 corpus pass (TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED, TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE) from the arm out dirs.

Arm dirs under the out dir, each holding the spy's ``corpus_tally.json``: FE42_T, GF123_T (Brief A keys, listed separately), URB42_T1, URB42_T2, URB42_PRE, FLW123_T, URB123_T, HERO_T, HERO_PRE.
Every pillar of every arm is shown against the committed anchor of the same run key (the T tree's fixture); the pillars the test itself checks are in bold, and the test's own verdict
is the test's. It decides nothing: out-of-tolerance rows get their measured value printed as numbers (a re-anchor proposal is an owner ask, ruled on by rpg-planner first).

Usage: corpus_pass_summary.py <out dir> --fixture <T tree's grade_anchors.json> [--r4-rows <r4 audit rows.jsonl>] [--out report.md]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corpus_attribution_summary import _anc, _num, _yn, event_log, fits, gate0, load, pillars  # noqa: E402, I001

BRIEF_A = (("FE42_T", "frontier_extended_seed42_200t"), ("GF123_T", "generated_frontier_3_42_seed123_200t"))
ITEMS = (("URB42_T1", "urban_political_seed42_200t", "main T"), ("URB42_PRE", "urban_political_seed42_200t", "PRE (096cd7414)"),
         ("FLW123_T", "frontier_living_world_seed123_200t", "main T"), ("URB123_T", "urban_political_seed123_1000t", "main T"),
         ("HERO_PRE", "hero_guild_routing_seed42_1000t", "PRE (096cd7414)"), ("HERO_T", "hero_guild_routing_seed42_1000t", "main T"))
HERO_LAST_KNOWN = "2.6891 at e293a8c71, 2.6201 at 6331ff211 (held anchor S 2.102; known entry to 2026-12-31)"
DIVERGENCE = "decision_divergence_detected"
CHECKED = {"FE42": ("NARRATIVE",), "GF123": ("COMBAT", "NARRATIVE"), "URB42": ("SOCIAL",), "FLW123": ("COMBAT", "NARRATIVE"), "URB123": ("SOCIAL", "ECONOMY"), "HERO": ("COGNITION",)}


def arm_doc(out_dir: str, arm: str) -> Optional[dict]:
    """One arm's spy output, or None when missing."""
    return load(os.path.join(out_dir, arm, "corpus_tally.json"))


def pillar_table(doc: dict, fixture_key: dict, r4: Optional[dict] = None) -> list[str]:
    """Every pillar: live score and grade, the committed anchor, whether it fits it, whether the test checks it, and (Brief A) r4's audit-row value."""
    own = {p: fixture_key.get(p) for p in CHECKED.get(doc.get("test"), ())}
    head = "| pillar | live score | live grade | committed anchor | fits | checked by the test |" + (" r4 audit row | equal |" if r4 is not None else "")
    lines = [head, "|---|---|---|---|---|---|" + ("---|---|" if r4 is not None else "")]
    for name, live in sorted(pillars(doc).items()):
        checked = name in own
        mark = "**" if checked else ""
        row = (f"| {mark}{name}{mark} | {_num(live.get('normalized_score'))} | {live.get('grade')} | {_anc(fixture_key.get(name))} | "
               f"{_yn(fits(live, fixture_key.get(name)))} | {'yes' if checked else 'no'} |")
        if r4 is not None:
            audit = r4.get(name, {}).get("norm")
            row += f" {_num(audit)} | {'-' if audit is None and live.get('normalized_score') is None else _yn(audit == live.get('normalized_score'))} |"
        lines.append(row)
    return lines


def arm_section(label: str, doc: Optional[dict], fixture_key: dict, r4: Optional[dict] = None) -> list[str]:
    """One arm: the test's own verdict, its out-of-tolerance rows as numbers, and the pillar table."""
    if doc is None or doc.get("positive_control") != "PASS":
        return [f"### {label}", "", f"- ARM {label} MISSING or VOID: " + ("; ".join((doc or {}).get("problems") or ["no output"])), ""]
    detail = " ".join(str(doc.get("verdict_detail") or "").split())
    lines = [f"### {label}", "", f"- TEST {doc['test']} {doc['verdict']}" + (f": {detail[:500]}" if detail else ""),
             f"- {doc['test_function']} at tree {doc['tree']}; event digest {str(doc.get('event_digest'))[:16]}; elapsed {doc.get('elapsed_s')} s"]
    for pillar in CHECKED.get(doc.get("test"), ()):
        live, anchor = pillars(doc).get(pillar, {}), (doc.get("anchors") or {}).get(pillar) or fixture_key.get(pillar)
        if fits(live, anchor) is False:
            lines.append(f"- OUT {label} {pillar}: live {live.get('grade')} {_num(live.get('normalized_score'))} vs anchor {_anc(anchor)} (numbers only; a re-anchor is an owner ask)")
    return lines + ["", *pillar_table(doc, fixture_key, r4), ""]


def divergence_view(doc: Optional[dict]) -> dict:
    """The decision_divergence_detected events of the arm's own log: count, distinct ticks and bodies, events-per-tick distribution, first and last tick."""
    path = event_log(doc) if doc else None
    if not path:
        return {}
    ticks: Counter = Counter()
    bodies: Counter = Counter()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if DIVERGENCE in line:
                row = json.loads(line)
                if row.get("event_type") == DIVERGENCE:
                    ticks[row["tick"]] += 1
                    bodies[row["entity_id"]] += 1
    return {"count": sum(ticks.values()), "ticks": len(ticks), "bodies": len(bodies), "max_per_tick": max(ticks.values(), default=0), "first": min(ticks, default=None),
            "last": max(ticks, default=None), "per_tick": dict(sorted(Counter(ticks.values()).items())), "top_bodies": bodies.most_common(5)}


def hero_section(out_dir: str, fixture: dict) -> list[str]:
    """HERO on PRE and T: COGNITION beside its decision_divergence_detected count and per-tick episode view, and the split of the move."""
    key = "hero_guild_routing_seed42_1000t"
    lines = ["## Hero guild routing s42 1000t COGNITION: grade beside the divergence count", "", f"- last known: {HERO_LAST_KNOWN}",
             f"- committed anchor at T: {_anc(fixture.get(key, {}).get('COGNITION'))}", "",
             "| run | COGNITION grade | normalized | raw | event_count | divergence events | distinct ticks | distinct bodies | max per tick | first / last tick |", "|---|---|---|---|---|---|---|---|---|---|"]
    values = {}
    for arm, label in (("HERO_PRE", "PRE (096cd7414: has #1072, lacks #1068)"), ("HERO_T", "T (main: #1072 and #1068)")):
        doc = arm_doc(out_dir, arm)
        if doc is None or doc.get("positive_control") != "PASS":
            lines.append(f"| {label} | MISSING or VOID | | | | | | | | |")
            continue
        cog, view = pillars(doc).get("COGNITION", {}), divergence_view(doc)
        values[arm] = cog.get("normalized_score")
        lines.append(f"| {label} | {cog.get('grade')} | {_num(cog.get('normalized_score'))} | {_num(cog.get('raw_score'))} | {cog.get('event_count')} | {view.get('count', '-')} | "
                     f"{view.get('ticks', '-')} | {view.get('bodies', '-')} | {view.get('max_per_tick', '-')} | {view.get('first')} / {view.get('last')} |")
    lines.append("")
    for arm in ("HERO_PRE", "HERO_T"):
        view = divergence_view(arm_doc(out_dir, arm))
        if view:
            lines.append(f"- {arm} per-tick view: events-per-tick distribution {view['per_tick']} (events per tick -> number of ticks); top bodies by episodes {view['top_bodies']}")
    if len(values) == 2:
        lines += ["", f"- SPLIT: last known {HERO_LAST_KNOWN.split(' at ')[0]} -> PRE {_num(values['HERO_PRE'])} = #1072 plus anything else on main since 6331ff211 (reported as that, not as the scorer alone); "
                  f"PRE -> T {_num(values['HERO_T'])} = #1068 ({values['HERO_T'] - values['HERO_PRE']:+.6f})"]
    return lines + [""]


def pair_section(out_dir: str) -> list[str]:
    """URB42 on T twice: verdict, every pillar value and the event digest."""
    outcome, detail = gate0(arm_doc(out_dir, "URB42_T1"), arm_doc(out_dir, "URB42_T2"))
    return ["## URB42 on T, run 1 vs run 2", "", f"- GATE0 URB42 {outcome}" + (f": {'; '.join(detail)}" if detail else ""), ""]


def r4_pillars(path: Optional[str], key: str) -> Optional[dict]:
    """Pillars of r4's first audit row of ``key`` (read only), or None."""
    if not path or not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    mine = [r for r in rows if r["key"] == key and r["rep"] == 1]
    return mine[0]["pillars"] if mine else None


def report(out_dir: str, fixture: dict, r4_path: Optional[str]) -> list[str]:
    """The full report."""
    lines = ["# Corpus pass on main (items 3+4)", "", "## Brief A keys, listed separately (all pillars; the tests' own path vs r4's audit rows)", ""]
    for arm, key in BRIEF_A:
        lines += arm_section(f"{arm} ({key})", arm_doc(out_dir, arm), fixture.get(key, {}), r4_pillars(r4_path, key) or {})
    lines += ["## The road-moved rows and the held row", ""]
    for arm, key, tree in ITEMS:
        lines += arm_section(f"{arm} ({key}, {tree})", arm_doc(out_dir, arm), fixture.get(key, {}))
    return lines + pair_section(out_dir) + hero_section(out_dir, fixture)


def main(argv: list[str]) -> int:
    """CLI: print (and optionally write) the report; exit 0."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out_dir")
    ap.add_argument("--fixture", required=True)
    ap.add_argument("--r4-rows")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    with open(args.fixture, encoding="utf-8") as fh:
        fixture = json.load(fh)
    text = "\n".join(report(args.out_dir, fixture, args.r4_rows)) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
