---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-ONE-REAL-RUN-CHECKS-THAT-A-LEARNED-RECIPE-IS-REPORTED
phase: open
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-ONE-REAL-RUN-CHECKS-THAT-A-LEARNED-RECIPE-IS-REPORTED

## Title
One real run checks that a learned recipe is reported, instead of two runs of which one checks nothing

## Status
BLOCKED

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 3; src none; layers 1

## Request Summary
Source: finding of rpg-planner-ubuntu, 2026-12-25 (measured by rpg-implementer-ubuntu). Status: ready.

`test_recipe_learned_fires_through_real_kernel_tick_once` stopped at its 60 s limit on the ubuntu host. Without the limit it takes 67 to 70 s on a copy of main and 60 to 69 s on a branch, at load 6 to 8.

## Scope
1. Delete that test. Its comment says that the result is documented and not asserted: when no recipe is learned it only warns.
2. `test_organically_learned_recipes_resolve_in_live_registry_after_real_ticks` runs the same world, seed and 500 ticks. In its loop, compare the `recipe_learned` events of the extractor with the recipes that bodies really gained in that tick; the two must be equal.
3. Record at which tick the first recipe is learned. If one is learned, the test fails when none is, and the run stops as soon as both checks have a case. If none is learned in 500 ticks, say so here and ask testing-planner before going on: then neither test ever checked anything.
4. Correct the texts in two other tests that name the deleted one.

## Out of Scope
- Raising the time limit of a test.
- Any change in `src/`.

## Acceptance Criteria
1. One real run is left, and it fails when the extractor drops a `recipe_learned` event (shown once with a patched extractor).
2. The ticket gives the tick of the first learned recipe and the time of the test before and after.
3. The hand-built tests of the event stay as they are and pass.

## Related Tickets
None

## Related Docs
None

## Related Stored Artifacts
None

## Related Code Areas
- `tests/unit/observability/test_event_extractor_identity.py`
- `tests/integration/domains/progression/test_recipe_reachability_under_real_kernel_tick.py`
- `tests/integration/strategic/test_occupation_change_reachability.py`

## Assumptions / Open Questions
- Whether a recipe is learned in these 500 ticks today is not known.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
Two tests play the same 500 ticks. One of them cannot fail on its result, and has no margin on a loaded host.

## Approach
One run, with a real comparison.

## Revert Path
Revert the commit; only test files change.

## Implementation Notes
2026-12-25, scope point 3: **no recipe is learned in 500 ticks.** One real run on main `ef881f92c` (`sandbox_world`, seed 42, `audit_mode`
and `no_frame_pacing`, host job q607): tick 500 reached after 37.5 s, 0 ticks with a gained recipe, 0 `recipe_learned` events, 0 governor
mode changes. So neither test ever exercised its check in this scene, as far as this run shows.

The cause is in the source, not in chance: a compiled world has an empty `building_tiles`, and the learning step of the blacksmith system
reads only that map, so it never matches there (comment at `BlacksmithSystem.enforce`; rpg-planner ruling of 2026-10-08, ticket
`TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD`). No compiled world can give either test a case. A state built by
hand with a blacksmith tile could. Waiting for testing-planner to choose the scene.

## Test Summary

## Files Changed

## Completion Summary
