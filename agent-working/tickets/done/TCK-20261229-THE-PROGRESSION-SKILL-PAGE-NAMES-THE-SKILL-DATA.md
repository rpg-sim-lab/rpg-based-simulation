---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-PROGRESSION-SKILL-PAGE-NAMES-THE-SKILL-DATA
phase: done
date: 2026-12-29
tags: [process-improvement]
---

# TCK-20261229-THE-PROGRESSION-SKILL-PAGE-NAMES-THE-SKILL-DATA

## Title
The progression skill page says how a passive skill bonus works since skills are data

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
rpg-planner's finding (2026-12-28): both copies of the progression-entities skill page teach `SkillKind.PASSIVE`, which #1484 removed.

## Scope
The one line on passive skill bonuses, in both copies.

## Out of Scope
The rest of the page.

## Acceptance Criteria
1. No skill page names `SkillKind`.
2. The line matches the merged leveling code.

## Related Tickets
None.

## Related Docs
None.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
The agent skill pages.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
An agent that follows the page looks for a class that no longer exists.

## Approach
Reword the line from the merged code.

## Revert Path
Revert the commit.

## Implementation Notes
Read against the merged #1484: a learned skill whose row has the evasion effect adds its power to evasion.

## Test Summary
No test: text only. A search finds no `SkillKind` in either copy.

## Files Changed
- `.claude/skills/progression-entities/SKILL.md`
- `.agents/skills/progression-entities/SKILL.md`

## Completion Summary
Both copies describe the data-driven skill rows.
