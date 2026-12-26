---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-AN-INTRUDER-LABEL-IS-READ-AS-A-FIGHT-ALREADY-ON
phase: inprogress
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-AN-INTRUDER-LABEL-IS-READ-AS-A-FIGHT-ALREADY-ON

## Title
An intruder that only stands there is counted as a danger
## Status
INPROGRESS
## Tier
hotfix
## Type
bug
## Priority
P2
## Route
R2
## Estimate
files 6; src small; layers 2
## Request Summary
The sites that only notice a danger ask hostility as if a fight were on, so a body whose only label is "intruder" counts as a danger anywhere, while the attack law refuses the blow (rpg-planner, 2026-12-26).
## Scope
- One shared context for the noticing sites: an intruder label counts only in a real fight.
## Out of Scope
- Detecting trespass. Contextual threat rows. Lead confirmation and partner choice.
## Acceptance Criteria
1. An idle intruder is on neither hostile list, adds no panic and holds no survival lock; one that closes in or struck does.
2. A threat row counts as before. The pinned verdict sites are unchanged.
## Related Tickets
- TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS
## Related Docs
- `docs/mechanics/04_strategic_cognition.md`; divergence 2.293
## Related Stored Artifacts
None (hotfix).
## Related Code Areas
- `src/engine/body_verdicts.py`
## Assumptions / Open Questions
None.
## Durable state, lifecycle and clocks
None.
## Problem
A wolf with little hp keeps away from, or lets its food wait for, a townsperson who only stands there.
## Approach
`noticing_context` leaves `intruding` False unless the pair is engaged; the sites keep their own verdict call.
## Revert Path
Revert the commit.
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
