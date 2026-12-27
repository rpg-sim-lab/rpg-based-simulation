---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE

## Title
A suspended project is resumed without a margin over the current one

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
files 3; src 20-80; layers 2

## Request Summary
rpg-planner (2026-12-26): divergence 2.143 calls the direct resume existing behaviour, not endorsed.

## Scope
- Ask rpg-designer whether every resume should contest the current project through the switch check.
- If yes, do so, and remove the special condition (`contest_suspended`) from the live-record route.

## Out of Scope
The switch check itself; the suspension lifetime.

## Acceptance Criteria
- Real kernel: a suspended record under the margin leaves the current project in place; one over it resumes.
- A locked current project is not displaced by the resume of a suspended one of another kind (the case of TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK: a guild join over a running, locked guild visit).
- A suspended project with no live current project beside it is still resumed at once.

## Related Tickets
TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK (same change; this ticket closes it)
TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE

## Related Docs
docs/engine/authoritative_mutation_pipeline_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE

## Related Code Areas
src/ai/goals/live_record_route.py

## Assumptions / Open Questions
Read on the code of 2026-12-26; check again before planning.
overlap scan: 2 hits, none a duplicate: TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED (a missing test of the same path) and TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP (at which step a plan resumes, not whether it should).

## Durable state, lifecycle and clocks
Any memory added here names its writer, its lifetime and its end in the plan.

## Problem
A winning goal with a suspended record resumes it at once, whatever the current project is worth; only a goal picked because a higher one was left out contests the current project.

## Approach
Ask the rule owner first.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
