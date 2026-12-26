---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-A-QUEST-THAT-ENDED-IS-NOT-PAID-BY-A-LATER-KILL
phase: open
date: 2026-12-27
tags: [bug]
---

# TCK-20261227-A-QUEST-THAT-ENDED-IS-NOT-PAID-BY-A-LATER-KILL

## Title
A quest that ended is not advanced or paid by a later kill

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 5; src 1-50; layers 1

## Request Summary
Found by rpg-implementer-3 (read, not run). A quest record that ended (`ProjectStatus.ABANDONED`: expired from #1443 on, given up after too many refusals from #1444 on) keeps `quest_status` ACTIVE. The kill rule, `QuestResolutionSystem.evaluate_combat_victory` in `src/engine/quests.py`, asks only for `quest_status`, so a later matching kill advances the ended hunt and the hall pays for it. The explore rule already asks `is_live_project`.

## Scope
`evaluate_combat_victory` skips a record that is not live (`is_live_project`), as the explore rule's caller does.

## Out of Scope
Changing `quest_status` when a record ends; the reward path itself.

## Acceptance Criteria
- [ ] A kill of the asked kind gives no quest update for an ABANDONED hunt, whatever ended it; the control, the same hunt live and also SUSPENDED, is advanced.
- [ ] Real kernel, two kinds of body: a body whose hunt ended kills the quarry and gets no coin and no quest experience; the control with the live hunt is paid.

## Related Tickets
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD
- TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
src/engine/quests.py; tests/unit/quest/; tests/mechanic_scenarios/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None new.

## Problem
The hall pays for a hunt the body gave up.

## Approach
One condition in the kill rule.

## Revert Path
Revert the pull request.

## Implementation Notes
`evaluate_combat_victory` skips a record for which `is_live_project` is false. No other src change. Divergence 2.318.
The kill rule's three skip checks (HUNT, ACTIVE, live) are one function, `_open_hunt`, to stay under the cognitive-complexity ceiling.

## Test Summary
Unrun: no test was run in the build step. `ruff check` passes on the two new test files; `src/engine/quests.py` reports findings that predate this change (complexity, imports).

## Files Changed
- src/engine/quests.py
- tests/unit/quest/test_an_ended_quest_is_not_advanced.py
- tests/mechanic_scenarios/test_a_hunt_that_ended_is_not_paid.py
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md

## Completion Summary
