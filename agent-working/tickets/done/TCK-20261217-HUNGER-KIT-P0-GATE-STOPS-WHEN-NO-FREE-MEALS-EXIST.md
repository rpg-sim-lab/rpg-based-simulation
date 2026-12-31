---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261217-HUNGER-KIT-P0-GATE-STOPS-WHEN-NO-FREE-MEALS-EXIST
phase: done
date: 2026-12-17
tags: [regression]
---

# TCK-20261217-HUNGER-KIT-P0-GATE-STOPS-WHEN-NO-FREE-MEALS-EXIST

## Title
The hunger kit's P0 gate stops every run, because no base arm has had free-meal users since #995

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R0

## Estimate
files 2; src 0; layers 1

## Request Summary
The hunger rows are required for food-touching PRs (the 11-19 rule). The kit's driver
(`/mnt/data2/rpg-measure/hungerkit/run_cells_hunger.sh`) runs `summarize_hunger.py --p0-only` on the base arm. It exits 5 when
EVERY base cell has zero free-meal users, and the driver then stops with rc 17. That stop was written for #781 (the free-meal
removal), where an own-job without free-meal users would not exercise the change. #995 removed free meals, so every base arm
now has zero free-meal users and every run stops at rc 17. Since q69, rpg-planner has ruled each time: skip the P0 stop, run the
fix arm only, summarize fully, compare P1. This ticket replaces that per-run ruling with a fixed kit rule. Filed by rpg-planner
2026-12-17.

## Scope
1. `summarize_hunger.py --p0-only` gets the post-#995 rule. Zero free-meal users in every base cell is the expected state: it is a
   PASS, printed as "P0: 0 free-meal users (expected since #995); P2 untestable". Any base free-meal user is a REGRESSION finding,
   printed with its rows, and it stops the kit (exit 5, as today).
2. The NO-ALTERNATIVE / unknown-alternative / ways_errors stops and the validity exit (1) stay unchanged.
3. The driver header and the kit README state the new rule. The old script is kept as a versioned copy (`.vN`) so a byte diff
   stays possible, and the new kit sha is recorded in this ticket.
4. Lanes running hunger rows use the new sha. Until it lands, the q69 ruling stands (fix arm only, full summarize, P1 compared).

## Out of Scope
- Changing P1/P2 or the V1 bar.
- Moving the hunger kit into the repo.

## Acceptance Criteria
- A base arm with zero free-meal users in every cell passes the P0 gate (rc 0), and the fix arm runs.
- A base arm with one free-meal user stops (exit 5) and prints a REGRESSION line naming the user. Check this with a mutant
  built from a REAL q75 base spy JSON (`/mnt/data2/rpg-measure/held-end/end_kit_v2/hunger_cells/`) with one user injected.
- Running the new script on the existing q75 base output reproduces its P1 table byte for byte.

## Related Tickets
- #781 (free-meal removal; the source of the P0 stop), #995 (removed free meals).

## Related Docs
- `/mnt/data2/rpg-measure/hungerkit/DESIGN_NOTE.md`, `README_host_queue.md` (host slot rules).

## Related Stored Artifacts
- q69 and q75 hunger outputs under `/mnt/data2/rpg-measure/`.

## Related Code Areas
- `/mnt/data2/rpg-measure/hungerkit/summarize_hunger.py` (`p0_only`), `run_cells_hunger.sh` (P0 gate, exit 17).

## Assumptions / Open Questions
- Assumes no world restores free meals on purpose. If one ever does, that is a design change that reopens this rule.

## Durable state, lifecycle and clocks
None: this is a measurement-kit change, with no simulation state.

## Problem
The P0 gate stops every hunger run (rc 17), because since #995 every base arm has zero free-meal users.

## Approach
Zero users becomes the expected PASS, and any user becomes a REGRESSION stop. The other P0 stops are kept.

## Revert Path
Restore the `.vN` copies of both kit files and point lanes back at the old sha.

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
It repairs a hunger kit that food changes no longer need (#1093 7883066824, 8024911069 a).

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261217-HUNGER-KIT-P0-GATE-STOPS-WHEN-NO-FREE-MEALS-EXIST: close, retired
```
