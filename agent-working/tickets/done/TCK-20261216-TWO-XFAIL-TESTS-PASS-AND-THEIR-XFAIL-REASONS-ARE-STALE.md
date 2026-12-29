---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261216-TWO-XFAIL-TESTS-PASS-AND-THEIR-XFAIL-REASONS-ARE-STALE
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-TWO-XFAIL-TESTS-PASS-AND-THEIR-XFAIL-REASONS-ARE-STALE

## Title
Two tests marked `xfail(strict=False)` XPASS in the kits' runs, and their xfail reasons no longer describe the code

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
files 2; src 0; layers 1

## Request Summary
The final test kit and the defeat-reseed check of the held-pursuit work (hand-run, executed) show two XPASS results, a test that is marked expected-to-fail and passes. With `strict=False` an XPASS is silent, so a stale marker hides whether the test still guards what its reason says.
1. `tests/integration/scenarios/test_content_foundation.py::test_quest_starts_in_urban_political` (`@pytest.mark.slow`, `@pytest.mark.xfail(strict=False, reason="E13A added quest_definitions but runtime quest activation not yet integrated (TCK-20260619-E13A-QUEST-DEFS)")`). It XPASSed in the slow step of final_v6 (q54, head e4566e7c4, `slow.out`, 69%). Its own docstring says the E13A dependency was done on 2026-06-20 and it "verifies the runtime quest engine activates at least one quest", so the reason is stale: the test passes because the runtime activates a quest.
2. `tests/mechanic_scenarios/test_hunting_kill_to_meat.py::test_a_kill_leads_to_the_meal_at_the_same_hunger_the_hunt_starts_at` (`xfail(strict=False, reason="timing-dependent: reproduces only when another project is appraised between kill and meal")`). It XPASSed in the not-slow mechanic_scenarios step of the same kit and of the q63 check (241 passed, 2 xfailed, 1 xpassed). The reason says it is timing dependent; an XPASS here may be the flaky half of that.

## Scope
1. For each test: decide, with the test's owner, whether the behaviour it guards is now correct (remove the xfail marker so a regression is red) or still conditional (keep it, and update the reason to say what is conditional).
2. If a marker is removed, run the test alone and in its file's order under the pinned governor and report the pass count over at least 5 runs including PYTHONHASHSEED variation (under a host slot from rpg-planner), so a flaky pass is not turned into a flaky red.
3. Consider `xfail_strict` for these two files only if the owner wants XPASS to be loud; that is a policy choice, not part of this ticket.

## Out of Scope
- Any src change.
- A repo-wide `xfail_strict` switch.

## Acceptance Criteria
- Each of the two tests either has no xfail marker, or has a reason that states what is still expected to fail.
- A removed marker comes with the repeated-run evidence of scope item 2.

## Related Tickets
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (the runs that showed the XPASSes)
- TCK-20260619-E13A-QUEST-DEFS (the old reason)

## Related Docs
- docs/testing/test_taxonomy.md

## Related Stored Artifacts
- None.

## Related Code Areas
- tests/integration/scenarios/test_content_foundation.py
- tests/mechanic_scenarios/test_hunting_kill_to_meat.py

## Assumptions / Open Questions
- The runs were on the held-pursuit head, not on main; the quest test is slow-only, so its XPASS shows in the slow step only.
- Whether the hunting test's XPASS is stable is not known: one run each.
- A filing only: no pickup now (owner #1093 7609112756, no todo pickups until M1 closes), unless it blocks an M1 gate (rpg-planner, 2026-12-16).
- When it is picked up, a removed marker needs repeated-run evidence of at least 5 runs, including PYTHONHASHSEED variation, under a host slot from rpg-planner.

## Durable state, lifecycle and clocks
N/A: test markers only.

## Problem
A stale `xfail(strict=False)` marker keeps a passing test from guarding its behaviour: tests/integration/scenarios/test_content_foundation.py:113 and tests/mechanic_scenarios/test_hunting_kill_to_meat.py:94.

## Approach
Re-judge each marker against what the test now does; remove it or rewrite its reason.

## Revert Path
Restore the marker.

## Implementation Notes
Judged on main ba74d3e42. Both marks stay; neither test is flaky in these runs.

- Quest (`test_quest_starts_in_urban_political`): the XPASS does not happen on main. It failed on five hash seeds (alone, and once in its file): no quest
  active or done after 400 ticks. Under the pinned governor it also found none, on two hash seeds. The reason text was stale and now says what fails.
  The test builds its own kernel without the pinned governor and takes about 203 s; the pinned run of the same world took about 10 s.
- Hunting (`test_a_kill_leads_to_the_meal_at_the_same_hunger_the_hunt_starts_at`): passed 5 of 5 alone and 5 of 5 in its file, before #1394. The mark
  is `strict=False` by owner decision (#1093 7696934760) and its reason is still true. rpg-planner, 2026-12-25: "TCK-20261116 is OPEN, partly
  overtaken. Its named cause, the region-stabilization goal outscoring the meal, is gone (#1352), so a pass on main after it is expected; passes from
  before say nothing. The second gap is not fixed: nothing makes a hunter keep eating its own kill. The behaviour is meant to hold, but it is not a
  gate yet: keep strict=False." Condition to remove the mark: 5 of 5 passes at the original staging on a main that contains #1394. The condition is
  also written in TCK-20261116-A-HUNGRY-HUNTER-EATS-ONE-PORTION-OF-ITS-KILL-THEN-WALKS-OFF-TO-AN-UNRELATED-PROJECT.

## Test Summary
- With `--runxfail`, PYTHONHASHSEED 0 to 4: quest 5 failed; hunting 5 passed alone and its file 5 passed each time.
- Pinned governor, PYTHONHASHSEED 0 and 1: the quest scene ends with no quest.

## Files Changed
- `tests/integration/scenarios/test_content_foundation.py` (the reason text of one mark)

## Completion Summary
Both tests keep their expected-failure mark, each with a reason that states what is still expected to fail.
