---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK
phase: done
date: 2026-12-24
tags: [strategy]
---

# TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK

## Title
A suspended join is resumed over a running visit without the switch check

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src <50; layers 1

## Request Summary
Do not start this ticket on its own (2026-12-27): TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE is the same change for every goal kind and closes this one with it.

Found by the independent review of TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES; the resume path is older than that change. Not dispatched.

State: a body's current project is a quest visit, ACTIVE and locked, and it also holds a SUSPENDED `guild_join` to the same hall. The join scores 26 and is best, `route_live_record` finds the suspended record and resumes it directly, and `evaluate_project_switch` is never asked. Neither the lock nor the retention margin of the visit counts, and the visit stays ACTIVE without being current.

The effect is that the body joins first, which is the intended order of the two; what is wrong is the way there.

## Scope
The SUSPENDED branch of `route_live_record`: a resume beside another live current project goes through the switch check, as the ACTIVE branch below it already does.

## Out of Scope
The order of join and visit.

## Acceptance Criteria
- A locked current project is not displaced by the resume of a suspended one of another kind.
- A suspended project with no live current project beside it is still resumed at once.
- Runs on the standard worlds are compared before and after: the branch serves every goal kind, not only the guild.

## Related Tickets
TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES, TCK-20261021-A-READMITTED-NEED-RESUMES-ITS-LIVE-PROJECT, TCK-20261207-A-DETOUR-THAT-ENDS-RESUMES-THE-FIRST-SUSPENDED-PROJECT-NOT-THE-ONE-IT-INTERRUPTED

overlap scan: the suspend and resume tickets in todos were read, none covers a resume over a locked project of another kind.

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
src/ai/goals/live_record_route.py, src/ai/goals/scorers.py (GuildNeedScorer docstring)

## Assumptions / Open Questions
Not seen in play. It needs a pending committed GUILD intention over a running join, and no code in src was found that creates one (src/systems/strategic_systems/intelligence.py only changes the status of an existing one); or a hall that goes and comes back while the join is suspended.

## Durable state, lifecycle and clocks
None new.

## Problem
A resume can take the place of a locked project without being weighed against it.

## Approach
Send the resume through the switch check when another live project is current; measure, since other goal kinds take the same branch.

## Revert Path
Revert the PR.

## Implementation Notes
Closed by the change of TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE. The lock holds only for a hurt or threatened body (STRAT-236); the join's own bid of 26 is also under the margin over a visit of 25.

## Test Summary
`test_a_paused_guild_join_does_not_displace_a_locked_guild_visit` in `tests/unit/strategic/test_project_lookup_live_record_first.py`. Runs on the standard worlds were not compared: no measurement form on this host.

## Files Changed
none (the change belongs to the ticket named above)

## Completion Summary
Done by TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE: a paused join meets the lock and the margin of a running visit.

## Disposition
SUPERSEDED

## Disposition Rationale
TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE makes the same change for every goal kind and holds the plan and the review (the resume through the switch check: commit f702751d2). The case of this ticket is the row `test_a_paused_guild_join_does_not_displace_a_locked_guild_visit` at tests/unit/strategic/test_project_lookup_live_record_first.py:372.
