---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261225-AN-OPEN-JOB-IS-FOUND-BY-ITS-OWN-ROLE-ID-NOT-BY-THE-OLD-ROLE-NUMBER
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-AN-OPEN-JOB-IS-FOUND-BY-ITS-OWN-ROLE-ID-NOT-BY-THE-OLD-ROLE-NUMBER

## Title
An open job is found by its own content role id, not by the old role number

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R3

## Estimate
files 8; src S; layers 4

## Request Summary
The design-fit look-back on stage 8a (PR #1232, run 2026-12-25 at the lead's request) returned OWNER_DECISION: the shared helper `open_job_of` and the load rule CAT-REL-021 find a job by the legacy role number, and no stage is named to remove that key.

## Scope
1. The two choosers (coming of age, job change) pick a content role id that declares `open_job`, and the act's target carries that id.
2. `open_job_of` and CAT-REL-021 stop keying on the legacy role number, so two open jobs may share one.
3. The legacy role number follows from the chosen role's own declaration, as today, until item 6 retires it.

## Out of Scope
Opening new jobs (which jobs are open is content, decided separately). Retiring the legacy role reads (item 6).

## Acceptance Criteria
- [ ] Two roles with one `legacy_engine_role` can both be open jobs, and a body can take either (kernel scenario with a control, at least two kinds).
- [ ] Today's three open jobs behave as before: same choices for the same bodies.
- [ ] No role id or number is matched in code.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION (the helper; option A was rpg-planner's ruling of 2026-12-22)
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (item 6; rows R3-17 and R3-18 are the two choosers and touch the same lines)
- TCK-20261222-PARTY-ROLE-COMES-FROM-A-DECLARED-ROLE-PROPERTY-NOT-AN-ID-LIST

## Related Docs
`docs/mechanics/01_entity_anatomy.md` and `docs/mechanics/04_strategic_cognition.md` (occupation and job change).

## Related Stored Artifacts
None yet.

## Related Code Areas
`src/content/open_job.py`, `src/content/validator.py`, `src/ai/coming_of_age.py`, `src/ai/goals/occupation_change_scorer.py`, `src/engine/intent/action_intent.py`, `src/systems/lifecycle_systems/lifecycle.py`

## Assumptions / Open Questions
- Accepted coupling until this ticket lands: #1093 8060681889 (owner, 2026-12-25).
- Best done with, or right after, rows R3-17 and R3-18, which rewrite the same choosers. rpg-planner decides the order.
- The choosers are goal code: no start before the cognition hold allows it (#1093 8024823309).

## Durable state, lifecycle and clocks
No new state. The saved field `IdentityComponent.occupation` already holds a content role id, so no save has to change.

## Problem
A second open job with the same legacy role number, for example a blacksmith beside the worker, is refused at load, and nothing says when that limit ends.

## Approach
Let the choosers name the content role. The review found the saved field neutral, so only the lookup and the act's target change.

## Revert Path
Revert the PR; no saved data changes.

## Implementation Notes
None yet.

## Test Summary
None yet.

## Files Changed
None yet.

## Completion Summary
None yet.
