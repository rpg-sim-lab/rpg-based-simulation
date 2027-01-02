"""The "Who is wounded?" table of the daily report, from the ``wounds`` block of each run of today's batch (``nightly_batch_wounds``), all runs added
together by day, group and wound kind. No ``src`` import. A run without the block is left out and counted.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Tuple

from tools.test_architecture.report_common import left_out_line

# ``Any`` below: cells of summary.json, a serialization boundary
Cells = Mapping[Tuple[str, int], Mapping[str, Any]]
Days = Dict[int, Dict[str, Dict[str, Any]]]
TITLE = "### Who is wounded?"
HEAD = "| Day | Who | Wound | Bodies wounded | Wounds at once, per wounded body | Share of body time wounded | Of that time, guarding |"
RULE = "|---|---|---|---|---|---|---|"
NONE = "–"
GROUPS = ("fighters", "others")
ANY = "any"
FOOT = ("<sub>Fighters struck or were struck that day; misses are not recorded. Time moving to cover is not shown: the record does not tell it from "
        "other repositioning.</sub>")


def _added(blocks: List[Mapping[str, Any]]) -> Days:
    days: Days = {}
    for block in blocks:
        for day, groups in block["days"].items():
            for name, found in groups.items():
                total = days.setdefault(int(day), {}).setdefault(name, {"ticks": 0, "kinds": {}})
                total["ticks"] += found["ticks"]
                for kind, counts in found["kinds"].items():
                    before = total["kinds"].get(kind, [0, 0, 0, 0])
                    total["kinds"][kind] = [a + b for a, b in zip(before, counts)]
    return days


def _rows(days: Days) -> List[str]:
    rows = []
    for day, groups in sorted(days.items()):
        for name in (group for group in GROUPS if group in groups):
            ticks, kinds = groups[name]["ticks"], groups[name]["kinds"]
            for kind in [ANY, *sorted(k for k in kinds if k != ANY)]:
                bodies, wounded, held, guarding = kinds.get(kind, (0, 0, 0, 0))
                at_once = f"{held / wounded:.1f}" if wounded else NONE
                guard_share = f"{guarding / wounded:.0%}" if wounded else NONE
                share = f"{wounded / ticks:.0%}" if ticks else NONE
                rows.append(f"| {day} | {name} | {kind.replace('_', ' ')} | {bodies:,} | {at_once} | {share} | {guard_share} |")
    return rows


def lines(cells: Cells) -> List[str]:
    """The sub-section for the runs of today's batch."""
    head = [TITLE, ""]
    blocks = [block for cell in cells.values() if "days" in (block := (cell.get("activity") or {}).get("wounds") or {})]
    if not blocks:
        return head + [HEAD, RULE, "|" + f" {NONE} |" * 7, ""]
    if len(blocks) < len(cells):
        head += [left_out_line(len(cells) - len(blocks), len(cells)), ""]
    return head + [HEAD, RULE, *_rows(_added(blocks)), "", FOOT, ""]
