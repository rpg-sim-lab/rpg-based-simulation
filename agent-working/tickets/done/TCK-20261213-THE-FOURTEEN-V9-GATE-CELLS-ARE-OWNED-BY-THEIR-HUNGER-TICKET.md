---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261213-THE-FOURTEEN-V9-GATE-CELLS-ARE-OWNED-BY-THEIR-HUNGER-TICKET
phase: done
date: 2026-12-13
tags: [testing]
---

# TCK-20261213-THE-FOURTEEN-V9-GATE-CELLS-ARE-OWNED-BY-THEIR-HUNGER-TICKET

## Title
The 14 V9 gate cells red on main are owned by their hunger ticket until 2026-12-27, and any other V9 cell stays red

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
The daily RPG gate on main (#1097, scheduled run 49025027723 at f737a204d) is red with 17 unowned fails, and `rpg_gate_known.yaml` is empty. rpg-planner owns the 14 V9 fails with TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL (P1, on main since #1116). On 2026-12-13 it asked for entries scoped to exactly those 14 (world, seed) cells, expiring 2026-12-27, added only once the ticket is on main. The 3 V3 fails get no entry: the owner ruled on 2026-12-02 that none is approved, so they stay red under TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS.

## Scope
1. One `fail` entry, `match: "V9"`, scoped by `cases` to the 14 (world, seed) cells, with no entity id. Ticket TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL, owner rpg-planner, expiry 2026-12-27.

## Out of Scope
- V3 entries (owner ruling 2026-12-02).
- Any V9 cause or fix (rpg-planner's ticket).

## Acceptance Criteria
- [x] AC1: the registry lint passes on the real file.
- [x] AC2: against run 49025027723's report, all 14 V9 fails are owned and the 3 V3 fails stay unowned.
- [x] AC3: a V9 on a cell outside the 14 (urban_political seed 43) is unowned.

## Related Tickets
- TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL (rpg-planner)
- TCK-20261202-TWO-UNOWNED-V3-STARVATIONS-ON-MAIN-AND-THE-V3-CELLS-THAT-COME-AND-GO-BETWEEN-RUNS

## Related Docs
- `tools/test_architecture/rpg_gate_known.yaml` (header: schema and `cases`)

## Related Stored Artifacts
N/A: hotfix.

## Related Code Areas
- `tools/test_architecture/rpg_gate_known.yaml`, `tools/test_architecture/known_reds.py` (read, not changed)

## Assumptions / Open Questions
- If the hunger ticket is not closed by 2026-12-27, extending the entry is rpg-planner's call, with a reason.

## Durable state, lifecycle and clocks
N/A: one registry entry with an expiry date; no simulation state.

## Problem
`tools/test_architecture/rpg_gate_known.yaml:16` held `known: []`, so every one of the 14 V9 cells reads as unowned on main although a ticket owns them.

## Approach
One scoped entry with the cells read from the run's own report, so a new V9 cell still turns the gate red.

## Revert Path
Delete the entry; the gate reports the 14 cells as unowned again.

## Implementation Notes
- Cells read from the `rpg-gate-report.json` artifact of run 49025027723, not typed by hand.
- Checked with `known_reds.lint_file` and `owner_of_finding` on that report (testing-planner, 2026-12-13): lint clean; 14 V9 owned, 3 V3 unowned; a V9 on urban_political seed 43 unowned. No pytest was run, because the host is in a measurement run; CI runs `tests/unit/tools/test_known_reds.py`, which lints the real file.

## Test Summary
Final: pass. Executed: the lint and ownership calls above. pytest is left to CI (`tests/unit/tools/test_known_reds.py` lints the real file).

## Files Changed
- tools/test_architecture/rpg_gate_known.yaml

## Completion Summary
The 14 V9 cells red on main are owned by TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL until 2026-12-27; the 3 V3 cells and any new V9 cell stay red. It stands alone: no other testing PR is open.
