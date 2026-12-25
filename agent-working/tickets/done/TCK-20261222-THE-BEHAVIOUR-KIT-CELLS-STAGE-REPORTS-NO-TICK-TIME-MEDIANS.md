---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261222-THE-BEHAVIOUR-KIT-CELLS-STAGE-REPORTS-NO-TICK-TIME-MEDIANS
phase: done
date: 2026-12-22
tags: [testing]
---

# TCK-20261222-THE-BEHAVIOUR-KIT-CELLS-STAGE-REPORTS-NO-TICK-TIME-MEDIANS

## Title
The behaviour kit cells stage reports no tick-time medians

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P3

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
`default.yaml` has `cells.timing` (seeds, ticks, repeats), and the config parses it, but the cells stage does not use it. Split off the cell-probe ticket by rpg-planner on 2026-12-22.

## Scope
The cells stage measures tick-time medians per world, base against head, with interleaved repeats, as `cells.timing` says, and reports them as notes.

## Out of Scope
A pass or fail line on the medians. Any change to `src/`.

## Acceptance Criteria
- A cells run reports base and head medians per world from `cells.timing`.
- Timing runs are separate from the hashed cells, so no spy is timed.

## Related Tickets
TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/behaviour_kit/

## Assumptions / Open Questions
Performance findings are flags only (owner #715 7277753834).

## Durable state, lifecycle and clocks
None.

## Problem
A behaviour change's tick cost is still measured by hand.

## Approach
Reuse the cell runner with no spies and time the tick loop.

## Revert Path
Revert the PR.

## Implementation Notes
## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
WONT-DO

## Disposition Rationale
It adds measurements to the per-PR behaviour kit, which one scenario per PR replaces (#1093 8024911069 a).

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261222-THE-BEHAVIOUR-KIT-CELLS-STAGE-REPORTS-NO-TICK-TIME-MEDIANS: close, retired
```
