---
status: active
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261203-ENTITYUPDATE-AND-COMBATUPDATE-MERGE-AND-IS-NOOP-ARE-HAND-WRITTEN-FIELD-CHAINS
phase: open
date: 2026-12-03
tags: []
---

# TCK-20261203-ENTITYUPDATE-AND-COMBATUPDATE-MERGE-AND-IS-NOOP-ARE-HAND-WRITTEN-FIELD-CHAINS

## Title
EntityUpdate and CombatUpdate merge and is_noop are hand-written per-field chains, so every new field adds complexity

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
Derive merge and is_noop from typed field metadata (concatenate / OR / last-wins / sum per field) rather than one hand-written operand per field in src/core/updates.py and src/core/update_models/combat.py. complexipy then stops growing with each field.

Rows this ticket retires (as measured in step 2):
- src/core/updates.py EntityUpdate.is_noop complexipy.
- src/core/updates.py EntityUpdate.merge complexipy.
- src/core/update_models/combat.py CombatUpdate.merge complexipy.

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
