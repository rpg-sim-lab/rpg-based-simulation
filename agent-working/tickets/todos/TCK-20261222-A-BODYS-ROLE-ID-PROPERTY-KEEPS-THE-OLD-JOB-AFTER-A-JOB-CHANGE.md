---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261222-A-BODYS-ROLE-ID-PROPERTY-KEEPS-THE-OLD-JOB-AFTER-A-JOB-CHANGE
phase: open
date: 2026-12-22
tags: []
---

# TCK-20261222-A-BODYS-ROLE-ID-PROPERTY-KEEPS-THE-OLD-JOB-AFTER-A-JOB-CHANGE

## Title
A body's role_id property keeps the old job after a job change

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 6; src 1-150; layers 2

## Request Summary
`identity.properties["role_id"]` is written when a body is built (`src/entities/archetype_factory.py:115`, `src/worldassembly/entity_spawner.py:154`) and by nothing on a job change. After one, `occupation` can say `guard` while `role_id` still says `citizen`. Found by the independent review of item 8 stage 8a and triaged by rpg-planner-ubuntu on 2026-12-22.

The stale value is already on main. Stage 8a, which writes `occupation` on a job change, makes the two labels disagree.

Readers of the property:
- `src/ai/goals/adventure_scorer.py:59`: picks the default cognition profile of the role, only when the body has no explicit `cognition_profile_id`.
- `src/entities/identity_resolver.py:88`: fills `role_id` of the resolved identity.

## Scope
- One label for a body's current work, with the two readers above moved to it.
- Ask rpg-planner whether a cognition profile follows the job, before moving the first reader.

## Out of Scope
The occupation writer (stage 8a). The party-role id lists (their own ticket).

## Acceptance Criteria
- [ ] After a job change, no reader of a body's current work gets the old job.
- [ ] The cognition-profile answer from rpg-planner is recorded here and tested.
- [ ] A test changes a body's job and checks both readers.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION
- TCK-20261222-PARTY-ROLE-COMES-FROM-A-DECLARED-ROLE-PROPERTY-NOT-AN-ID-LIST

## Related Docs
- docs/guidelines/intentional_divergences.md 2.282
- docs/mechanics/01_entity_anatomy.md (Identity Fields)

## Related Stored Artifacts
None.

## Related Code Areas
src/entities/archetype_factory.py, src/worldassembly/entity_spawner.py, src/ai/goals/adventure_scorer.py, src/entities/identity_resolver.py

## Assumptions / Open Questions
- Does a cognition profile follow the job? rpg-planner's call.
- Found by reading, not by a run.

## Durable state, lifecycle and clocks
`role_id` is durable body state set at build. The fix either stops it being read as the current job or keeps it in step with the job.

## Problem
Two labels name a body's work, and only one follows a job change.

## Approach
Choose one label for the current work and move the readers to it.

## Revert Path
Revert the PR.

## Implementation Notes
None yet.

## Test Summary
None yet.

## Files Changed
None.

## Completion Summary
Open.
