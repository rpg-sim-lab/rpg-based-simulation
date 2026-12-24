"""Deaths by killer as a markdown table, built only from the cell jsons (``cause_record.deaths``), never from the record files.

A restarted job moves a reused cell's record file away, so the tally in the json is the one source. Before a cell is printed its joint rows are added up
again and compared with the four numbers the reader gave; a difference is a kit defect and a STOP. A side with no usable record reads "not measured",
never 0. No verdict, limit or finding is drawn from the numbers.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Optional, Sequence, Tuple

SIDES = ("base", "head")
NO_KILLER, UNKNOWN_KILLER = "none", "unknown"
UNKNOWN_IN_READER = "None/None"  # how the reader names a killer with no identity
OFF_LINE = "Deaths by killer: not printed, the cause record was off."
REMOVED = "REMOVED"
REMOVED_LABEL = "REMOVED (left alive, not a death)"


def check_sums(label: str, deaths: Dict[str, Any]) -> List[str]:
    """STOP lines for a cell whose joint rows do not add up to the reader's total, by_cause, by_victim and by_killer."""
    got: Dict[str, Counter] = {"by_cause": Counter(), "by_victim": Counter(), "by_killer": Counter()}
    total = 0
    for cause, victim, killer, count in deaths["rows"]:
        total += count
        got["by_cause"][cause] += count
        got["by_victim"][victim] += count
        if killer != NO_KILLER:
            got["by_killer"][UNKNOWN_IN_READER if killer == UNKNOWN_KILLER else killer] += count
    wrong = [f"total {total} != {deaths['total']}"] if total != deaths["total"] else []
    wrong += [f"{key} {dict(value)} != {deaths[key]}" for key, value in got.items() if dict(value) != deaths[key]]
    return [f"cells: death table: {label}: the joint rows do not add up to the reader's numbers: {w}" for w in wrong]


def _why_not(doc: Optional[Dict[str, Any]]) -> Tuple[int, str]:
    """(order in the reason list, text) for a cell with no tally; a broken record is listed first."""
    if doc is None:
        return 2, "not measured: cell did not run"
    record = doc.get("cause_record") or {}
    if record.get("tree_has_record") is False:
        return 1, "not measured (tree too old)"
    return 0, f"NOT MEASURED: record missing or refused: {record.get('error') or 'the cell json holds no tally'}"


def build(docs: Dict[str, Dict[str, Any]], worlds: Sequence[str], seeds: Sequence[int], record_on: bool) -> Tuple[List[str], List[str]]:
    """``(markdown lines, stops)`` for every expected base and head cell of the matrix."""
    if not record_on:
        return [OFF_LINE], []
    stops: List[str] = []
    rows: List[str] = []
    reasons: List[Tuple[int, str]] = []
    measured = 0
    for world in sorted(worlds):
        for seed in sorted(seeds):
            tallies: Dict[str, Optional[Counter]] = {}
            for side in SIDES:
                label = f"cells_{side}_{world}_s{seed}"
                doc = docs.get(label)
                deaths = ((doc or {}).get("cause_record") or {}).get("deaths")
                if deaths is None:
                    tallies[side] = None
                    order, text = _why_not(doc)
                    reasons.append((order, f"- {label}: {text}"))
                    continue
                measured += 1
                stops += check_sums(label, deaths)
                tallies[side] = Counter({(c, v, k): n for c, v, k, n in deaths["rows"]})
            for cause, victim, killer in sorted(set().union(*[t for t in tallies.values() if t])):
                cells = [str(tallies[s][(cause, victim, killer)]) if tallies[s] is not None else "not measured" for s in SIDES]
                rows.append(f"| {world} | {seed} | {REMOVED_LABEL if cause == REMOVED else cause} | {victim} | {killer} | {cells[0]} | {cells[1]} |")
            totals = [str(sum(tallies[s].values())) if tallies[s] is not None else "not measured" for s in SIDES]
            rows.append(f"| {world} | {seed} | total |  |  | {totals[0]} | {totals[1]} |")
    lines = ["### Deaths by killer", "", f"measured: {measured} of {2 * len(worlds) * len(seeds)} cells", "",
             "| world | seed | cause | victim | killer | base | head |", "|---|---|---|---|---|---|---|", *rows]
    if reasons:
        lines += ["", *[text for _, text in sorted(reasons)]]
    return lines, stops
