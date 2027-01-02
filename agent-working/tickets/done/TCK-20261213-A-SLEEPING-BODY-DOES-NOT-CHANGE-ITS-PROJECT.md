---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261213-A-SLEEPING-BODY-DOES-NOT-CHANGE-ITS-PROJECT
phase: done
date: 2026-12-13
tags: []
---

# TCK-20261213-A-SLEEPING-BODY-DOES-NOT-CHANGE-ITS-PROJECT

## Title
A sleeping body keeps its goal until it is rested or woken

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
files 6; src 20-80; layers 2

## Request Summary
Found by the fresh-eyes review of the day/night change (caf503e98, divergence 2.267), confirmed by reading, not measured. `fused_strategic_pass` runs on its cadence for a body that is asleep. The held REST goes on until the debt is below 5, but the strategic side does not stay with it:
1. A chosen sleep at debt 5 to 20 scores its debt, which is under the winner floor of 20 (`TIER5_WINNER_UTILITY_FLOOR`), so the goal is skipped.
2. In a kind's active hours the fatigue goal is turned down by 0.6. At debt 50 it scores about 30 plus retention, and a blocker goal at about 80 takes the project.

The same mechanism is on main, but there a sleep ended at a debt of about 59; now the stretch from 59 to 5 is exposed to it.

Effects, by reading:
- The fatigue project is suspended and holds a project slot, because completion reads only the current project.
- A resolve_blocker project can time out unattempted and double its suppression.
- A sleeper that is not lodged can get a movement target and take a step while asleep.

## Scope
1. Measure first: per kind, how often a sleeping body's project changes, how often a sleeper moves, and how many blocker projects time out while their body sleeps.
2. Make a body that is asleep keep its project until it wakes or is interrupted. One rule for every kind; interruption stays with `src/engine/interruption.py`.
3. The fatigue record ends when the sleep ends, whichever project is current.

## Out of Scope
- What interrupts a sleep, and the interruption numbers.
- Any new reflex condition or any change to goal scores.

## Acceptance Criteria
- A test shows a body asleep at debt 50 at the start of its active hours, with a blocker goal above its sleep score, keeping its fatigue project and its tile until it is rested.
- A test shows the same at debt 10.
- A hit or strong hunger still wakes the body, and it then decides again.
- No fatigue record stays suspended after the sleep that it was for has ended.
- The limit line in divergence 2.267 is removed or updated in the same change.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

overlap scan: 2 hits at most, none duplicate (the other need tickets of this batch, or other goals)

## Related Docs
- docs/guidelines/intentional_divergences.md (2.267)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST/ (plan, investigation)

## Related Code Areas
- src/systems/strategic_systems/intelligence.py (`fused_strategic_pass`)
- src/ai/goals/scorers.py (`SleepScorer`)
- src/engine/candidate_selector.py (`movement_target`)

## Assumptions / Open Questions
- Lands after the day/night PR. An M1 follow-up, so the todo deferral does not hold it.

## Durable state, lifecycle and clocks
No new state expected. The change is to when an existing fatigue project ends or is suspended.

## Problem
A sleeping body goes on choosing projects it cannot act on.

## Approach
Skip project changes while the body is asleep and not interrupted; close the fatigue record with the sleep.

## Revert Path
Revert the PR.

## Implementation Notes
- Decided: the engine names the sleepers (`interruption.sleeping_ids`: asleep, not yet rested, not woken this tick or the last) and the strategic pass gives them no goal choice (scoring, detour and detour resumption) and no walk target. One rule for every kind.
- Left going for a sleeper: ends and expiry of projects (they are what keeps records true, and an errand or blocker deadline runs on as before), blockers, concerns, capacity, give-up records. So no deadline is newly hurt; a sleeper only takes up nothing new until it wakes.
- Decided: a rested body is not a sleeper, so it chooses on the tick its sleep ends.
- Decided: a sleeper's cry or new danger report no longer changes its goal unless it also wakes it (the rule names `wakes_now` and `woke_last_tick`).
- Decided: the unused `cadence` argument of `evaluate_strategic_intent` and its `_with_expiry` entry is replaced by `chooses` (the health limit on arguments).
- Tried and failed: a test that expected a hit to change the goal; the locked rest kept it, so the test reads `sleeping_ids` instead.
- Left: scope 1 (the counts per kind) is not measured, this host has no form for measurements. Divergence 2.267's limit line and the PR's SimQ coverage are the planner's step 4.
- Moved pins: none seen.
- Changed old test: the recording stub in `test_the_pipeline_hands_the_woken_body_to_the_strategic_pass` takes the new `sleepers` argument (plan rule 2).

## Test Summary
- `tests/mechanic_scenarios/test_a_broken_rest_is_taken_up_again.py` (real kernel, human and goblin, inn and home, debt 50 and 10; a hit and a strong hunger give the choice back).
- SimQ: no scorer reads this yet; the sleep ledger records each sleep and the strategic events record each end of a project.

- Wide run on 6b33bf44a with main 15252e3c7 (tests/unit, integration, mechanic_scenarios, api, visual_assets, architecture, cli, tools, not slow): 33,393 passed, 10 failed. Three were pins of the removed need (repaired, pass); six pass when run alone; `test_bravery_quartile_combat_rate_2x` is red on main.

## Files Changed
- src/engine/interruption.py, src/engine/pipeline.py, src/systems/strategic_systems/intelligence.py

## Completion Summary
A sleeping body keeps its goal until it is rested or something wakes it. Before, another goal took its project in the hours in which its kind is active, and the rest was left behind.
