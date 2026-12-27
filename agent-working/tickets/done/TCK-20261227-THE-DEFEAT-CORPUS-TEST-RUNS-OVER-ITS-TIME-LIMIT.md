---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-DEFEAT-CORPUS-TEST-RUNS-OVER-ITS-TIME-LIMIT
phase: done
date: 2026-12-27
tags: []
---

# TCK-20261227-THE-DEFEAT-CORPUS-TEST-RUNS-OVER-ITS-TIME-LIMIT

## Title
The defeat corpus test runs over its time limit

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
Agreed with rpg-planner, 2026-12-27. The test stops at the first seed with a death by defeat. The first two seeds have none any more, so it runs over its 60 seconds.

## Scope
Seed 44 goes first. The window and the other seeds stay.

## Out of Scope
A wider window, a longer time limit, a scripted defeat.

## Acceptance Criteria
- The test passes inside its time limit, with the same five seeds and the same window.

## Related Tickets
- TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN

## Related Docs
None.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tests/mechanic_scenarios/test_entity_death_authority_boundary.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None: a test only.

## Problem
tests/mechanic_scenarios/test_entity_death_authority_boundary.py:206: on main 0d46379f8, first death by defeat within 400 ticks: seed 42 none, 43 none, 44 at tick 83, 45 at 297, 46 at 121. Each empty seed costs about 55 seconds.

## Approach
The order of the seeds decides only the time, because the test takes the first seed with a defeat.

## Revert Path
Revert the commit.

## Implementation Notes
On the branch of pull request 1456 the ticks are: 44 at 83, 42 at 220, 43 none, 45 at 297, 46 at 121.

## Test Summary
The test passes in 8 seconds on the branch of pull request 1456.

## Files Changed
- tests/mechanic_scenarios/test_entity_death_authority_boundary.py

## Completion Summary
Seed 44 runs first. The law, the window and the five seeds are unchanged.
