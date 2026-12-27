---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES
phase: open
date: 2026-12-27
tags: [cognition]
---

# TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES

## Title
A goal names the record it pursues, and a detour returns to what it interrupted

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 37; src 101-400; layers 4

## Request Summary
First of four pull requests of cognition slice 5 (plans that surely resume). The design review of 2026-12-27 (findings 1, 5, 10 and 11) found that a goal finds "its" project by kind, so a nearer node's bid ends the step of a plan, and that a detour resumes whichever suspended project comes first. No new record is made here.

## Scope
1. A typed `project_id` on the goal score, set by a goal that already holds its record (a held quest now, a plan step later). Routing looks at it first.
2. The lookup by kind skips a record that belongs to something else (a quest, later a plan) unless the score names it.
3. A detour resumes the project it interrupted, not the first suspended one.
4. Two untyped ends get a typed reason: twenty rejections in a row (`_MAX_CONSECUTIVE_REJECTIONS`), and a dead shop.
5. Remove the reader of `CommittedIntention` (nothing writes it; its empty hash entry stays) and the unfed `goal_queue` bonus in the scoring; the campaign record stays.

## Out of Scope
Ambition, plan and weariness records, the plan's bid, the exempt place, the errand count (the next three pull requests).

## Acceptance Criteria
- [ ] Real kernel, two kinds of record: a bid for another target of the same kind no longer ends a named record; the control without a name still supersedes.
- [ ] A body with two suspended projects returns from a detour to the one it interrupted.
- [ ] A world with no quest and no detour gives the same goals as before, or every difference is named.

## Related Tickets
- TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP (the slice)
- TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS
- TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP/design_fit_review.md

## Related Code Areas
src/ai/goals/live_record_route.py; src/ai/goals/base.py; src/systems/strategic_systems/intelligence.py; src/systems/strategic_systems/detour.py

## Assumptions / Open Questions
Quests PR 2 is on main first: it holds the first named record.

## Durable state, lifecycle and clocks
None new. Two ends of an existing record get a typed reason.

## Problem
A goal finds its project by kind, so a record with an aim of its own is ended by any other goal of that kind.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
- 2026-12-27 (rpg-planner): plan read and approved as written (two build steps, one pull request). The two parity-ledger rows may be edited in this pull request, because the tests they name are deleted with their rule. Divergence 2.315. Start only when quests PR 2 is on main.

## Test Summary

## Files Changed

## Completion Summary
