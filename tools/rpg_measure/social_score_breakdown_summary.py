"""Side-by-side A vs B table of two ``social_score_tally_spy.py`` outputs (TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED).

Usage::

    python -I social_score_breakdown_summary.py <a.json> <b.json> --expect-a 42.108 --expect-b 31.599 [--out breakdown.md]

Stdlib only. States what the numbers show and no cause: per tag count / summed delta / share / first and last tick for each arm and the B - A raw-point move; the
normaliser row; the positive-control lines (each arm's own, plus each arm's normalized_score against the independently recorded value to 3 decimals); the
contract and fight/level counts from the event histogram; the 100-tick bins of the tags that move most.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

CONTRACT_EVENTS = ("contract_offer_created", "contract_offer_accepted", "contract_expired_offer", "contract_milestone_completed", "contract_completed", "contract_lapsed")
# Fight and level events are matched by name in the histogram, not assumed: every event type whose name carries one of these words gets a row.
FIGHT_WORDS = ("combat", "attack", "kill", "death", "died", "level", "xp")


def load(path: str) -> dict:
    """One arm's out json."""
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def movers(a: dict, b: dict, top: int = 3) -> List[str]:
    """The tags with the largest |B - A| summed delta (raw points), largest first; an unmoved tag is never listed."""
    tags = sorted(set(a["per_tag"]) | set(b["per_tag"]))
    moves = {t: b["per_tag"].get(t, {}).get("sum_delta", 0.0) - a["per_tag"].get(t, {}).get("sum_delta", 0.0) for t in tags}
    return sorted((t for t in tags if moves[t] != 0.0), key=lambda t: (-abs(moves[t]), t))[:top]


def expected_line(label: str, doc: dict, expected: Optional[float]) -> str:
    """The arm's normalized_score against the independently recorded value, compared to 3 decimals."""
    got = doc["social"]["normalized_score"]
    if expected is None:
        return f"- {label}: normalized_score {got!r} (no expected value given)"
    if got is None:
        return f"- {label}: normalized_score None vs expected {expected}: FAIL"
    return f"- {label}: normalized_score {got:.6f} vs expected {expected}: {'PASS' if round(got, 3) == round(expected, 3) else 'FAIL (gap ' + format(got - expected, '+.6f') + ')'}"


def _fmt(value: object) -> str:
    if value is None:
        return "-"
    return f"{value:.3f}" if isinstance(value, float) else str(value)


def _span(row: dict) -> str:
    return f"{_fmt(row.get('first_tick'))}-{_fmt(row.get('last_tick'))}"


def tag_table(a: dict, b: dict) -> List[str]:
    """The per-tag A vs B table."""
    lines = ["| tag | A count | A sum | A share | A first-last | B count | B sum | B share | B first-last | B - A sum | event types (A / B) |", "|---|" + "---|" * 10]
    for tag in sorted(set(a["per_tag"]) | set(b["per_tag"])):
        ra, rb = a["per_tag"].get(tag, {}), b["per_tag"].get(tag, {})
        types = f"{ra.get('by_event_type', {})} / {rb.get('by_event_type', {})}"
        lines.append(f"| {tag} | {ra.get('count', 0)} | {_fmt(ra.get('sum_delta', 0.0))} | {_fmt(ra.get('share_of_raw'))} | {_span(ra)} | {rb.get('count', 0)} | "
                     f"{_fmt(rb.get('sum_delta', 0.0))} | {_fmt(rb.get('share_of_raw'))} | {_span(rb)} | {_fmt(rb.get('sum_delta', 0.0) - ra.get('sum_delta', 0.0))} | {types} |")
    return lines


def normaliser_table(a: dict, b: dict) -> List[str]:
    """raw_score, the denominator's inputs and the result, plus the refused add() calls, scorer errors and tree changes."""
    keys = ("raw_score", "event_count", "negative_count", "last_event_tick", "tick", "denominator", "normalized_score", "grade")
    lines = ["| | A | B |", "|---|---|---|"]
    lines += [f"| {k} | {_fmt(a['social'].get(k))} | {_fmt(b['social'].get(k))} |" for k in keys]
    lines += [f"| add() returned False | {a['add_returned_false']} | {b['add_returned_false']} |", f"| scorer errors | {a['scorer_errors']} | {b['scorer_errors']} |",
              f"| tree changed paths | {a['tree_changed_count']} | {b['tree_changed_count']} |"]
    return lines


def count_table(a: dict, b: dict, key: str) -> List[str]:
    """Contract counts and every fight/level-looking event type, from one histogram (``event_histogram`` = engine names, ``translated_histogram`` = as scored)."""
    ha, hb = a[key], b[key]
    names = list(CONTRACT_EVENTS) + sorted(n for n in set(ha) | set(hb) if n not in CONTRACT_EVENTS and any(w in n.lower() for w in FIGHT_WORDS))
    lines = ["| event type | A | B | B - A |", "|---|---|---|---|"]
    lines += [f"| {n} | {ha.get(n, 0)} | {hb.get(n, 0)} | {hb.get(n, 0) - ha.get(n, 0):+d} |" for n in names]
    return lines


def bins_table(a: dict, b: dict, tags: List[str]) -> List[str]:
    """Per 100-tick bin, for the given tags: when the arms part."""
    lines: List[str] = []
    for tag in tags:
        ra, rb = a["per_tag"].get(tag, {}), b["per_tag"].get(tag, {})
        keys = sorted(set(ra.get("bins_count", {})) | set(rb.get("bins_count", {})), key=int)
        lines += [f"**{tag}**, per 100-tick bin (count A / B; summed delta B - A)", "", "| bin | A | B | B - A delta |", "|---|---|---|---|"]
        for k in keys:
            d = rb.get("bins_delta", {}).get(k, 0.0) - ra.get("bins_delta", {}).get(k, 0.0)
            lines.append(f"| {k} | {ra.get('bins_count', {}).get(k, 0)} | {rb.get('bins_count', {}).get(k, 0)} | {d:+.3f} |")
        lines.append("")
    return lines


def render(a: dict, b: dict, expect_a: Optional[float], expect_b: Optional[float]) -> str:
    """The whole breakdown.md."""
    top = movers(a, b)
    lines = ["# SOCIAL per-rule breakdown, A vs B", "", f"- A: {a['tree']} (run {a['run_id']})", f"- B: {b['tree']} (run {b['run_id']})", "", "## Positive control", "",
             f"- A own: {a['positive_control']} {a['problems']}", f"- B own: {b['positive_control']} {b['problems']}",
             expected_line("A", a, expect_a), expected_line("B", b, expect_b), "", "## Normaliser", ""]
    lines += normaliser_table(a, b) + ["", "## Per tag", ""] + tag_table(a, b) + ["", "## Raw counts, engine event names", ""] + count_table(a, b, "event_histogram")
    lines += ["", "## Raw counts, as the hub scores them (after translation)", ""] + count_table(a, b, "translated_histogram")
    lines += ["", "## Largest moves (|B - A| summed delta, raw points; no cause stated)", ""]
    lines += [f"{i}. {t}: {b['per_tag'].get(t, {}).get('sum_delta', 0.0) - a['per_tag'].get(t, {}).get('sum_delta', 0.0):+.3f}" for i, t in enumerate(top, 1)]
    lines += ["", "## When the arms part (bins of the largest moves)", ""] + bins_table(a, b, top)
    return "\n".join(lines) + "\n"


def main(argv: List[str]) -> int:
    """Render, write --out if given, print."""
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--expect-a", type=float, default=None)
    ap.add_argument("--expect-b", type=float, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    text = render(load(args.a), load(args.b), args.expect_a, args.expect_b)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
