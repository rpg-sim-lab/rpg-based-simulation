---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261201-THE-COIN-TOTAL-DROPS-BY-TWENTY-AND-FORTY-ON-NO-BODY-AND-THE-CAUSE-IS-NOT-LOCATED
phase: done
date: 2026-12-01
tags: [economy]
---

# TCK-20261201-THE-COIN-TOTAL-DROPS-BY-TWENTY-AND-FORTY-ON-NO-BODY-AND-THE-CAUSE-IS-NOT-LOCATED

## Title
The world coin total drops by 20 (tick 142) and 40 (tick 2196) on no body in frontier_living_world, and the cause is not located

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-12-01 from the strip's P5 trace (#715 7304233063; act_strip/p5trace_p52/trace.txt 04d0ebb8; frontier_living_world, seed 42, 5000 ticks, 2bebc51e). Reported only; post-M1. No claim of a bug.

Executed: the kit's coin total (bodies plus buildings, corpses, treasuries) fell by 20 at tick 142 and by 40 at tick 2196; the body golds did not change in those ticks. On main 86cf9178 stage 1 had one such transition in crowded and frontier and the strip head two; the main run's tick and amount were not recorded. None in urban on either.

A guess to check, not a claim (rpg-designer): the kit's coin total holds no ground items, so a coin purse dropped on the ground would read as a loss.

## Scope
1. Locate: which object lost the coin at 142 and 2196, on main and on the current head, with ground coin purses counted.
2. If a real sink exists: rpg-designer rules; else close as a measurement limit and fix the kit's total.

## Out of Scope
Any economy change before 1.

## Acceptance Criteria
- Each transition is named (object, amount, writer), on both versions.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE (found while measuring it)
- TCK-20261119-RECRUIT-CHEST-AND-CRAFTING-COSTS-DEBIT-THE-PAYER-WITH-NO-PAYEE: a likely explanation to check first (a recruit, chest or crafting cost debits a payer and has no payee); if it explains both amounts, close this one into it.
- overlap scan: grep of open tickets for coin total, 2026-12-01; the one above is related, not a duplicate by its text.

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/act_strip/p5trace_p52, stage1_strip1

## Related Code Areas
- src/core/conservation.py

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
- Building, corpse, treasury and ground-item coin.

## Problem
A coin total falls with no body paying.

## Approach
Locate first.

## Revert Path
Revert the fix commit; no state migration.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
DECISION-RECORDED

## Disposition Rationale
PR #1311 (commit 457dcbb9f) runs the coin check on every tick and names the tick and the amount of a leak. The two drops this ticket saw were never located.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261201-THE-COIN-TOTAL-DROPS-BY-TWENTY-AND-FORTY-ON-NO-BODY-AND-THE-CAUSE-IS-NOT-LOCATED: close, retired
```
