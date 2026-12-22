"""Compactions on the context pilot seats, their cost, and the `precompact` rows, from this host's transcripts.

TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT. Skeleton: the constants are the ticket's, the
measures are not written yet.

Read-only. Message text is never kept or printed; only counts, lengths, paths of note reads, and seat names.
"""
from __future__ import annotations

import sys

PILOT_SEATS = ("testing-planner", "testing-implementer")
CONTEXT_SEATS = ("testing-implementer-2",)  # shown beside the pilot seats, not a control
PILOT_START = "2026-12-22T09:58:00Z"
PILOT_END = "2026-12-29T10:00:00Z"
PILOT_COMPACTIONS = 10
CROSSING_AT = 250_000
IDLE_GAP_MINUTES = 45
CLEAR_BASELINE_ITE = 550_000  # study #634 7801916927: 320k crossing to /clear + 230k start-up


def main() -> int:
    print("context_pilot_report: not implemented yet", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
