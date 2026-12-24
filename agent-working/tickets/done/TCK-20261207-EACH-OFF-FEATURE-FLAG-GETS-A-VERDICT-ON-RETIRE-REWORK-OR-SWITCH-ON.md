---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON

## Title
Each of the 17 off feature flags gets a recorded verdict: switch on, rework or cut

## Status
DONE

## Disposition
SUPERSEDED

## Disposition Rationale
Folded into TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS on 2026-12-09 (#1045 7539452891), which is now closed with a verdict for all 17 flags (#1093 8026826158; rows F1 to F17 of its stored verdicts.md, read on commit c5a1ed39c).

## Tier
standard

## Type
chore

## Priority
P2

## Request Summary
W1 of TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1, after M1. rpg-designer drafts a per-flag verdict from the A3 trial evidence and each flag's recorded reason. This folds in cognition design topic B6 (fate of each dormant layer). The owner decides each verdict.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

Moved 2026-12-09 (owner direction, #1045 7539452891): this verdict pass is folded into TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS, the first item of the cognition milestone, which widens it to dead paths. Close this ticket into that one when the new ticket opens.

## Scope
1. A per-flag table: evidence from A3, the recorded reason, the proposed verdict, and the follow-up ticket.
2. The owner's verdicts are recorded on the approvals issue.
3. Follow-up tickets are filed per verdict.

## Out of Scope
- Flipping flags here. Each switch-on is its own ticket with its own proof.

## Acceptance Criteria
- All 17 flags have an owner verdict, logged.
- Follow-ups are filed.
- rollout_flag_decisions and feature_flags.md are updated.

## Related Tickets
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME

## Related Docs
- docs/guides/feature_flags.md
- docs/plans/systemic_world/rollout_flag_decisions_m1.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/domains/optimization/feature_flags.py

## Assumptions / Open Questions
- Waits for M1 to end and for TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME's evidence.

## Durable state, lifecycle and clocks
Flag defaults only, via follow-ups.

## Problem
Dormant layers have no decided fate.

## Approach
Evidence, then a designer draft, then the owner's verdicts.

## Revert Path
Docs only.

## Implementation Notes
None.

## Test Summary
No tests: records only.

## Files Changed
This ticket.

## Completion Summary
Closed into the wider verdict pass; nothing was done here.
