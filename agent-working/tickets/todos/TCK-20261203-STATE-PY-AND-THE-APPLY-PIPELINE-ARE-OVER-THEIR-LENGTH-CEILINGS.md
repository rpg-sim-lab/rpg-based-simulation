---
status: active
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261203-STATE-PY-AND-THE-APPLY-PIPELINE-ARE-OVER-THEIR-LENGTH-CEILINGS
phase: open
date: 2026-12-03
tags: []
---

# TCK-20261203-STATE-PY-AND-THE-APPLY-PIPELINE-ARE-OVER-THEIR-LENGTH-CEILINGS

## Title
state.py, the apply pipeline's refine and the trust strip are over their length ceilings

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner as the retiring ticket for code-health ceiling raises taken in levelling step 2 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; lane A's full chain on a5bdd12e3, executed). Per the ceiling-raise rule, each raise names a ticket that brings the value back under, and this is that ticket.

## Scope
- Move more component models out of src/core/state.py, as src/core/pregnancy.py and src/core/fight.py do.
- Make AuthoritativeApplyPipeline.refine a declared phase list rather than one long sequence of run_phase calls.
- Make TrustBoundaryPhase.strip reset worker-forbidden fields from a declared set rather than one line per field.

Rows this ticket retires (as measured in step 2):
- src/core/state.py module-length.
- src/engine/pipeline.py AuthoritativeApplyPipeline class-length and refine function-length.
  - M1 item 4 S1 (TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES) raised both again by +5 for the known_places phase block (a repeat raise on this same ceiling); its lines go back out with the declared phase list.
- src/engine/pipeline_phases/trust.py TrustBoundaryPhase.strip function-length.

## Out of Scope
Any behaviour change. Engine optimisation (owner 11-30). This is structure only.

## Acceptance Criteria
1. Each row above is back at or under its pre-step-2 ceiling, and that ceiling is lowered back in the same change.
2. Behaviour is identical: the affected tests pass unchanged, and a same-seed gate-world compare shows no difference.

## Related Tickets
TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Related Docs
docs/guidelines/python_code_standard.md

## Related Stored Artifacts
/mnt/data2/rpg-measure/fightxp/out3/code_health_rowdiff.out (step 2 full chain).

## Related Code Areas
See Scope.

## Assumptions / Open Questions
Final numbers come from the step 2 rerun and are recorded in the ceiling-raise owner ask.

## Durable state, lifecycle and clocks
None.

## Problem
Step 2 had to raise these ceilings to the measured value, because the honest code fix was structural and out of its scope.

## Approach
A structural split, with no logic change.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
