---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE
phase: open
date: 2026-12-27
tags: [combat, testing]
---

# TCK-20261227-THE-BRAVERY-TEST-CANNOT-TELL-ITS-LIMIT-FROM-CHANCE

## Title
The test that brave heroes fight more cannot tell its limit from chance

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
`test_bravery_quartile_combat_rate_2x` asserts, over 24 seeds, that the bravest quarter of the heroes spends at least 1.5 times as much time on `combat_engage` as the least brave quarter. Main now sits on that limit, so any change of the world can turn the test red or green.

Measured 2026-12-27, main 1e02979e1 against the helper branch d3b06916e (no other difference in method):

| seeds | main | helper branch |
|---|---|---|
| 1 to 24 (the test's own) | 1.540 | 1.402 (red) |
| 25 to 72 (chosen before looking) | 1.476 (would be red) | 1.630 |
| all 72 | 1.497, 95% interval 1.29 to 1.75 | 1.550, 95% interval 1.37 to 1.75 |

The top quarter is above the bottom one in 48 of 72 seeds on main and 55 of 72 on the branch.

## Scope
2027-01-01: part 1, the scene, is built (testing-planner). Parts 2 and 3 are rpg-planner's: what this test checks belongs to the game's seats (rpg-private#2 8280745333).

1. One scene through the real kernel, at least three kinds, same body and situation, only bravery differs (rpg-designer and rpg-planner, 2026-12-27):
   - clearly winning odds: both the bravest and the least brave fight;
   - hopeless odds with a way out: neither fights;
   - odds in between, computed from the data numbers so that a retune does not break the scene: the brave one fights, the least brave does not;
   - over the steps of bravery in between, the choice switches at most once and never back;
   - control 1: equal bravery gives the equal choice; control 2: with bravery's weight at 0 the in-between row shows no difference.
2. LAST, only when the scene is green: ask the owner, through the lead, whether the world-wide ratio may be reported with its interval instead of asserted at 1.5, with one weak check left: the lower end of the interval stays above 1.0. This loosens a gate, so no planner decides it. Until then the test and its limit stay as they are.
3. Then remove the entry in `tools/test_architecture/slow_known_reds.yaml`.

## Out of Scope
- Changing the 1.5 limit or the seed list to turn the test green.
- Any change of how bravery works.

## Acceptance Criteria
- [x] The scene passes for three kinds with every row and both controls.
- [ ] The owner's answer on the world-wide ratio is cited, and the test matches it.
- [ ] The known-red entry is gone.

## Related Tickets
- TCK-20260810-COMBAT-BRAVERY-QUARTILE-ENGAGEMENT-INVERSION (set the 1.5 limit from a measured 1.74)
- TCK-20261101-SLOW-KNOWN-RED-FOR-THE-BRAVERY-QUARTILE-TEST (a red under 1.5 is never answered by a re-tuned floor)
- TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED (found here)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- tests/integration/scenarios/test_entity_differentiation.py
- tests/mechanic_scenarios/

## Assumptions / Open Questions
- Open: why the ratio fell from 1.74 (August) to about 1.5. Bodies now answer hits, and children and guards changed since. Not looked into; 1.497 over 72 seeds is the new reference.

## Durable state, lifecycle and clocks
None.

## Problem
The test cannot tell a loss of bravery from chance, so its red says nothing and its green says little.

## Approach
Prove the effect of bravery in one controlled scene; ask the owner about the world-wide ratio afterwards.

## Revert Path
Revert the PR that lands it.

## Implementation Notes
Step 1 (the scene) is built and green. Step 2 (the world-wide ratio, the known-red entry) is not started. Differences from plan.md:
- The gap is set by two things that must agree: the foe's true power and what the observer believes about the foe's kind. `judge_power` goes by the belief before the observer has seen the foe and by the true power after, so setting one alone gave a different gap inside the run (run q1469: a bravery 0 body started on a foe built as strong as itself). The observer's attack (20) puts it in power band 1, which leaves room for one weaker and two stronger gaps.
- The weights of control 2 are zeroed where the settings are bound (`BidRules` in `decision_settings`), not in the cached value: every kernel warms a new catalog and binds again, so a patched cache was replaced (run q1464).
- The factor on bravery in `src/ai/personality.py` is left on for control 2.

## Test Summary
Host queue run q1475 on 06d7a5eb17 (the new scene file and `tests/static`): 275 passed, 1 warning; mypy passed on the new file. Ruff passed on it. The scene file's own run time was not measured, so it has no `slow` marker yet.

## Files Changed
- `tests/mechanic_scenarios/test_the_braver_of_two_equal_bodies_starts_the_fight.py` (new)

## Completion Summary
