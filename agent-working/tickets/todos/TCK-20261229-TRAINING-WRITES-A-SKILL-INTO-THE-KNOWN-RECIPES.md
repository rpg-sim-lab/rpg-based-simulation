---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-TRAINING-WRITES-A-SKILL-INTO-THE-KNOWN-RECIPES
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-TRAINING-WRITES-A-SKILL-INTO-THE-KNOWN-RECIPES

## Title
Training writes the taught skill into the known recipes, never into the learned skills

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src under 50 lines; layers 1

## Request Summary
When a teacher trains a student and the student accepts, the taught skill's id is added to the student's known recipes. The student's learned skills stay as they were, so it can never use the skill. Found by rpg-designer while planning the growth changes (2026-12-28), confirmed by rpg-planner in the source.

Low priority because nothing in the game starts training today: only the action router and two tests name the action.

## Scope
- An accepted training adds the skill to the student's learned skills.
- Before any brain or schedule may start training: the student must meet the skill's requirements (the requirements arrive with TCK-20261227-SKILLS-BY-NATURE-AND-NEED).

## Out of Scope
- Giving a body a reason to train another.
- Teaching recipes.

## Acceptance Criteria
- [ ] After an accepted training the student's learned skills hold the skill and its known recipes are unchanged.
- [ ] A refused training changes neither.
- [ ] The existing teaching test reads the learned skills.

## Related Tickets
- TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA (same area; land after it)
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED

## Related Docs
- docs/world_rules/capability-progression/learning-adaptation.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/domain/core_actions.py
- tests/unit/social/test_teach.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new state: an existing field is written instead of a wrong one.

## Problem
See the request summary.

## Approach
Write the skill to the learned skills in the student's update.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
