"""The "What is begun again and again?" table of the daily report, from the ``restarts`` block of each run of today's batch (``nightly_batch_restarts``),
all runs added together by act and by what stopped it. No ``src`` import. A run without the block is left out and counted.
"""
from __future__ import annotations

from typing import Any, List, Mapping, Tuple

from tools.test_architecture.nightly_batch_restarts import of_cells
from tools.test_architecture.report_common import left_out_line

# ``Any`` below: cells of summary.json, a serialization boundary
Cells = Mapping[Tuple[str, int], Mapping[str, Any]]
TITLE = "### What is begun again and again?"
HEAD = "| Act | Stopped by | Bodies |"
RULE = "|---|---|---|"
NONE = "–"
FOOT = "<sub>A body counts when it began the same act on the same target and had it stopped three times in a row.</sub>"


def lines(cells: Cells) -> List[str]:
    """The sub-section for the runs of today's batch."""
    head = [TITLE, ""]
    blocks = [block for cell in cells.values() if "groups" in (block := cell.get("restarts") or {})]
    if not blocks:
        return head + [HEAD, RULE, "|" + f" {NONE} |" * 3, ""]
    if len(blocks) < len(cells):
        head += [left_out_line(len(cells) - len(blocks), len(cells)), ""]
    rows = [f"| {act.replace('_', ' ')} | {reason.replace('_', ' ').lower()} | {bodies:,} |" for act, reason, bodies in of_cells(blocks)]
    if not rows:
        return head + ["No body did.", "", FOOT, ""]
    return head + [HEAD, RULE, *rows, "", FOOT, ""]
