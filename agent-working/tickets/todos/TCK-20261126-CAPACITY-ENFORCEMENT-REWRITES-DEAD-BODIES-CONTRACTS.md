---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261126-CAPACITY-ENFORCEMENT-REWRITES-DEAD-BODIES-CONTRACTS
phase: open
date: 2026-11-26
tags: [cognition, lifecycle]
---

# TCK-20261126-CAPACITY-ENFORCEMENT-REWRITES-DEAD-BODIES-CONTRACTS

## Title
Capacity enforcement keeps rewriting a dead body's contracts every few ticks.

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-26 as a cognition-backlog item, DEFERRED until after M1 (owner #715 7187036170). rpg-designer classed it SKIPPABLE (not blocking DEATH-CLOSES).

Evidence (executed; the DEATH-CLOSES own-job run, S9 #715 7185997232, result #715 7187444028; kit 18f7b53c7 SUMS 05d688a9; summary /mnt/data2/rpg-measure/deathproj_run/out_fix_stage1/death_closes_project_summary.json sha256 e83078e8):
- The read-only wrapper on CapacityEnforcementPhase.enforce counted writes to a dead-or-dying body's strategic fields while it held a live project.
  - On main 4af5ef2a3 (BASE): 172 / 170 / 91 rows in crowded_frontier / frontier_living_world / urban_political (s42, 5000 t).
  - In the 300 t smoke, 55 rows were on DEAD bodies, every few ticks (rpg-designer, drafts/rpg-designer-deathcloses-kit-v3-go-review.md sha256 b0479326).
- With the DEATH-CLOSES fix (f5a520daf), the rows drop to 32 / 30 / 15, all on `dying` bodies on their death tick and none on dead ones, because a dead body no longer holds a live project.
- So the remaining question is whether capacity enforcement should touch a dead body's contracts at all (other contract kinds, after death).

## Scope
- Find which contract fields capacity enforcement rewrites on dead bodies (with the DEATH-CLOSES fix in place), and whether any of those writes is visible to a living reader.
- Decide with rpg-designer: skip dead bodies in enforcement, or leave it (harmless churn).

## Out of Scope
- Changing DEATH-CLOSES.
- Any change during M1, unless it turns out to be a hard issue blocking an M1 item (then bring the evidence to rpg-planner).

## Acceptance Criteria
- A typed statement of what enforcement writes on dead bodies after DEATH-CLOSES, with counts.
- A rpg-designer ruling; if it's a change, it comes with a test that enforcement leaves a dead body unchanged.

## Related Tickets
- TCK-20261031-DEATH-CLOSES-NO-PROJECT (the measurement that found this)
- TCK-20260527-COG-CAPACITY-ENFORCEMENT (the origin of the phase)
- overlap scan: search_docs run 2026-11-26, no duplicate.

## Related Docs
- docs/mechanics/04_strategic_cognition.md (capacity enforcement)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/deathproj_run/out_base_stage1, out_fix_stage1 (phase_rows)

## Related Code Areas
- CapacityEnforcementPhase.enforce (src/systems/strategic_systems/)

## Assumptions / Open Questions
- Are the dead-body writes idempotent no-ops (same value written back) or real changes? Not read yet.

## Durable state, lifecycle and clocks
- None new.

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
