"""The "Is worn gear mended?" table of the daily report, from the ``mending`` block of each run of today's batch (``nightly_batch_mending``), all
runs and days added together by shown kind. No ``src`` import. A run without the block is left out and counted.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Mapping, Tuple

from tools.test_architecture.report_common import left_out_line

# ``Any`` below: cells of summary.json, a serialization boundary
Cells = Mapping[Tuple[str, int], Mapping[str, Any]]
TITLE = "### Is worn gear mended?"
NAMES = ("smith", "kit", "at_zero", "refused", "second")
HEAD = "| Kind | Mended at a smith | Mended with a kit | Days a piece was at 0 | Errands refused | Second visits without a fight |"


def lines(cells: Cells, label_of: Callable[[str], str]) -> List[str]:
    """The sub-section for the runs of today's batch."""
    head = [TITLE, ""]
    blocks = [block for cell in cells.values() if "days" in (block := cell.get("mending") or {})]
    if not blocks:
        return head + ["Not measured: no run has these numbers.", ""]
    if len(blocks) < len(cells):
        head += [left_out_line(len(cells) - len(blocks), len(cells)), ""]
    total: Dict[str, Dict[str, int]] = {}
    for block in blocks:
        for kinds in block["days"].values():
            for species, counts in kinds.items():
                row = total.setdefault(label_of(species), dict.fromkeys(NAMES, 0))
                for name in NAMES:
                    row[name] += counts[name]
    if not total:
        return head + ["No piece was mended, broken or refused a mend.", ""]
    table = [HEAD, "|---|---|---|---|---|---|"]
    for kind, row in sorted(total.items()):
        table.append(f"| {kind} | " + " | ".join(f"{row[name]:,}" for name in NAMES) + " |")
    return head + table + [""]
