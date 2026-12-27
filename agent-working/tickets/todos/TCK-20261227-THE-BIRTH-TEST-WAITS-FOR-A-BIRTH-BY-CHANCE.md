---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE
phase: open
date: 2026-12-27
tags: [testing]
---

# TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE

## Title
The test of a newborn's inherited traits waits for a birth by chance

## Status
OPEN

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
`test_a_real_birth_produces_a_correctly_blended_genetic_profile_within_range` checks that a newborn's traits are a blend of its parents'. To get a newborn it runs one world (frontier_living_world, seed 42) for 3000 ticks and hopes for a birth. It fails with "frontier_living_world must produce at least one real two-parent birth within 3000 ticks".

Two things make its answer chance:
- one seed: any change of the world can move the births of that seed past tick 3000 or to none;
- the kernel runs with the live load governor, so the speed of the host can change the run.

Measured 2026-12-27 with the governor pinned, main 64421f78f against the branch of TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE (4ac831eb9), two-parent births within 3000 ticks:

| seed | main | branch |
|---|---|---|
| 42 (the test's) | 0 | 0 |
| 43 | 11 | 14 |
| 44 | 11 | 10 |
| 45 | 8 | 15 |
| 46 | 9 | 4 |
| 47 | 4 | 0 |
| all | 43 | 43 |

So the test would be red on main too with the governor pinned. Without the pin it was red twice on that branch and green once with the branch's rules switched off; main itself was not run without the pin.

## Scope
1. Stage the birth: two grown, fed, healthy bodies of one kind beside each other through the real kernel, pinned governor, until the young is born; at least two kinds, one of them not a person. Then the same checks of the inherited traits as today.
2. Control: two bodies that cannot have young (one of them a child) give none in the same time.

## Out of Scope
- Another seed or a longer run to turn the test green.
- Any change of the birth rules or rates.

## Acceptance Criteria
- [ ] The test does not depend on a birth by chance or on the speed of the host.
- [ ] The checks of the inherited traits are unchanged.

## Related Tickets
- TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE (found there)
- TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE (the same fault in another test)

## Related Docs
- docs/mechanics/05_world_evolution.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- tests/simulation_quality/test_reproduction_cohort_seeding_corpus.py
- tests/helpers/scenario.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
A red says nothing about inheritance, and a green needs luck.

## Approach
One staged scene instead of a long run of a whole world.

## Revert Path
Revert the PR that lands it.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
