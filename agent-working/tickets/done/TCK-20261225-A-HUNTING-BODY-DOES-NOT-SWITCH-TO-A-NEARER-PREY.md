---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY

## Title
A hunting body does not switch to a nearer prey

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 3; src small; layers 1

## Request Summary
With the scored brain the swing follows the chosen target, so a hunter with a hunt on prey x no longer strikes a prey y that is nearer (accepted loss, rpg-planner ruling on q501). The ruling asked whether the next strategic pass can then choose y. Read from the code, not run: it does not choose y for being nearer.

## Scope
- A hunting body with a nearer prey in view can re-point its hunt, decided by the strategic pass (not by tactical scoring).

## Out of Scope

Letting a swing hit a body that is not the chosen target.

## Acceptance Criteria
1. Through the kernel: a hunter with a hunt on x and a clearly nearer prey y comes to hunt y, or the ruling that it keeps x is recorded.
2. A hunter does not flip between two preys at near-equal distance.

## Related Tickets
TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md

## Related Code Areas
src/systems/strategic_systems/; tests/unit/tactical/test_surv07_hunt_project_grid.py

## Assumptions / Open Questions
Inferred from the code: a hunger-to-hunger switch needs the lock to expire and a score above the current one plus the retention margin, the live score replaces the current one for the same kind, and an entity target is never re-pointed.

## Durable state, lifecycle and clocks

None new: the hunt project holds its target. The step for the quarry left behind ends FAILED in the same project.

## Problem

A hunter walked past prey at its side toward the one it had named earlier, however far that had run.

## Approach

The hunt changes to another prey only when the walk to it is less than half the walk to the quarry (`hunt_switch_travel_share`, data), and never while the hunter swings, has the quarry in reach or has already hurt it.

## Revert Path
Revert the PR.

## Implementation Notes
Plan section 4 of TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH.

Decided:
- The strategic pass re-reads the nearest prey (`_chosen_prey` in `opening_steps.py`). It changes only when the walking time to the other prey is under `hunt_switch_travel_share` (0.5, first value, not measured) of the time to the quarry.
- A hunter stays with a quarry that is still perceived prey when it is swinging, has the quarry in reach, or has already hurt it.
- The change is a new objective in the same project; the left quarry's objective is FAILED. `repoint_hunt_to_nearer` sets that after the one re-point.

Tried and failed:
- A sixth parameter on `repoint_to_consume` for the left status: code health rejected it.

Left to do:
- Finding closed (planner, 60-tick trace of the same scene): after the switch both prey stand beside the hunter and strike it. It strikes the one the hunt did not name, and a strike at another body suspends the running project (`_suspension_for`, on purpose). Its blows then stay on that one body: the chase does not swing, only the goal record pauses. The hunt taken up after such a fight chooses its prey afresh; accepted.
- A switch is seen only at the strategic pass (about every ten ticks).
- Docs, divergence and parity entries are rpg-planner's.

Moved pins: none seen. Changed old tests: `test_pursuit_settings.py` asserts the shipped values and now includes the switch share (plan section 4 adds it).

## Test Summary
Engine, ai and hunter scenario file: 4457 passed, 3 skipped. Strategic, perception calibration, pursuit settings and hunt scenarios: 1427 passed, 1 xpassed. Import contracts 18 kept, mypy no new errors, code health 0 new. Not verified on this host: five tests in tests/unit/tools and tests/architecture exceeded the resource time limit (see the run report).

## Files Changed
- data/content/movement/pursuit_settings.yaml, src/content/pursuit_settings.py, src/content/schema.py
- src/ai/goals/opening_steps.py, src/ai/goals/live_record_route.py
- tests/mechanic_scenarios/test_a_hungry_hunter_goes_after_the_prey_it_senses.py, tests/unit/content/test_pursuit_settings.py

## Completion Summary

A hunt moves over to clearly nearer prey and does not swing between two at about the same distance. Both are kernel scenes with a control.
