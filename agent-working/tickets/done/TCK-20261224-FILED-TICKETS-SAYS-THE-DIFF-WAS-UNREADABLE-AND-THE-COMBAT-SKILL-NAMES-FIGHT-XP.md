---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-FILED-TICKETS-SAYS-THE-DIFF-WAS-UNREADABLE-AND-THE-COMBAT-SKILL-NAMES-FIGHT-XP
phase: done
date: 2026-12-24
tags: [process-improvement, skills]
---

# TCK-20261224-FILED-TICKETS-SAYS-THE-DIFF-WAS-UNREADABLE-AND-THE-COMBAT-SKILL-NAMES-FIGHT-XP

## Title
"Filed tickets" says when its list may be wrong, and the combat skill names fight XP

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 7; src 0; layers 1

## Request Summary
The two optional suggestions of agent-working-planner-u24's review of PR #1298 (1298#8029570934).

## Scope
1. `tools/delivery/pr_render.py`: when git cannot give the merge-base diff, "Filed tickets" says that the list may name tickets that only main filed.
2. Both copies of the combat-mechanics skill: every body that fought and is alive when the fight closes gains fight XP.
3. Addition to #1315 (it closed TCK-20261224-MONITORING-ROW-FROM-A-SUBFOLDER-LANDS-IN-A-STRAY-FOLDER): `load_refusals()` in `tools/agent-monitoring/manual_actions.py` also reads from the checkout root, and main's subfolder test gets a worktree case.

## Out of Scope
The other sections that use the same diff.

## Acceptance Criteria
1. A test shows the line when the merge-base diff fails, for a body with and without a closing ticket, and not otherwise.
2. The skill agrees with `docs/mechanics/02_combat_laws.md` §4, and both copies are equal.
3. A test: a refusal recorded in a subfolder is found from there and from the root.

## Related Tickets
TCK-20261224-PR-RENDER-LISTS-MAINS-TICKETS-WHEN-THE-BRANCH-IS-BEHIND, TCK-20261224-COMBAT-SKILL-STATES-RETIRED-REWARDS-REBIRTH-AND-WOUND-RULES

## Related Docs
docs/mechanics/02_combat_laws.md §4

## Related Stored Artifacts
None.

## Related Code Areas
tools/delivery/pr_render.py, .claude/skills/combat-mechanics/SKILL.md, .agents/skills/combat-mechanics/SKILL.md

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Without a merge-base diff the section (`tools/delivery/pr_render.py:828` at 48bcada27) lists main's tickets as the branch's and does not say so. The skill named only the killer's XP.

## Approach
Pass the "diff was readable" flag the render already has to the section.

## Revert Path
Revert the commit.

## Implementation Notes
- The line shows only when there is a filed ticket to list.
- Scope 3 was added after the close: this branch had fixed the subfolder ticket a second time. Main's fix from #1315 stays; only what it did not cover is kept.

## Test Summary
Two new render tests: the line shows for a body with and without a closing ticket when the merge-base diff fails, and not otherwise. The refusal test fails on main's code (20ab251a5) and passes with the change; the worktree cases pass on both. Test files of the changed modules: 686 passed.

## Files Changed
- `tools/delivery/pr_render.py`, `tests/tools/test_delivery_pr_render.py`
- `tools/agent-monitoring/manual_actions.py`, `tests/tools/test_monitoring_subfolder_writes.py`
- `.claude/skills/combat-mechanics/SKILL.md`, `.agents/skills/combat-mechanics/SKILL.md`

## Completion Summary
"Filed tickets" says when git could not give the branch's own diff, and both copies of the combat skill name the XP that every surviving fighter gains. A refusal recorded in a subfolder is found from any folder of the checkout.
