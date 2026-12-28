---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261203-EVENT-SHAPERS-PY-IS-ONE-MODULE-OVER-ITS-LENGTH-CEILING
phase: done
date: 2026-12-03
tags: []
---

# TCK-20261203-EVENT-SHAPERS-PY-IS-ONE-MODULE-OVER-ITS-LENGTH-CEILING

## Title
event_shapers.py is one module over its length ceiling, and ProgressionShaper.shape keeps growing guards

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner as the retiring ticket for code-health ceiling raises taken in levelling step 2 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; lane A's full chain on a5bdd12e3, executed). Per the ceiling-raise rule, each raise names a ticket that brings the value back under, and this is that ticket.

## Scope
Split src/observability/event_shapers.py into one module per shaper family, and move ProgressionShaper's per-entity eligibility guards into one helper.

Rows this ticket retires (as measured in step 2):
- (module-length is retired by the existing TCK-20261117-SPLIT-EVENT-SHAPERS-BELOW-ITS-LINE-CEILINGS, which the ceiling row cites; not this ticket.)
- src/observability/event_shapers.py ProgressionShaper.shape complexipy.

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
Done in one branch with TCK-20261117-SPLIT-EVENT-SHAPERS-BELOW-ITS-LINE-CEILINGS. `ProgressionShaper.shape` is split by concern and its eligibility guards are in `_eligible_identity`.

## Test Summary
- The split ticket's same-seed shaper event stream compare (byte-equal, 6674 events) replaces the gate-world compare in criterion 2 (#1093 8024911069 (a)).
- `codebase.health check` passes; the `ProgressionShaper.shape` complexipy row is gone.

## Files Changed
- src/observability/shapers/progression.py
- codebase/baselines/code_health_exceptions.jsonl

## Completion Summary
Both rows this ticket names are retired; no behaviour change.
