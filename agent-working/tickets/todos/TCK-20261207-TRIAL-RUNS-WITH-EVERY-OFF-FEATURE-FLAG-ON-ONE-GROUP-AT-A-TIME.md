---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME

## Title
Trial runs on the gate worlds with every off feature flag on, one flag group at a time, measured with the three-view review and the goal-variety metrics

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P2

## Request Summary
Cognition part A3, widened by the owner to all 17 off flags (7471418804), on lane C after A1 and A2. This is measurement only: **no flag is flipped on main**, and the owner decides any flag (later, through W1). In default worlds, 17 of 24 flags in src/domains/optimization/feature_flags.py are OFF on main 40f51a393.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
Four trial arms on the 3 gate worlds, s42, 5000 t, each in a frozen archive tree with the flags set for that run only. Each arm has its own S9 and runs one at a time on the host. Thinking goes first.
1. **Thinking:** SELF_MODEL_COGNITION, MEMORY_UPDATE, HABIT_BIAS_ACTION_STYLE, ROLE_MODEL_IMITATION, INFORMATION_INTENT_EXECUTION, INFORMATION_HUB_ACCUMULATION.
2. **World:** WORLD_EMERGENCE, WORLD_CAPABILITY_LAYER, CREATURE_TERRITORY_LIFECYCLE.
3. **Progression and arcs:** PROGRESSION_EVOLUTION, LIFE_ARC_CAMPAIGNS, ADVENTURE_ROUTING.
4. **Reproduction and creatures:** REPRODUCTION_MAGICAL_DEMONIC_PATH. Question 1 below asks where CREATURE_TERRITORY_LIFECYCLE belongs.

Before each arm, read each flag's recorded reason (docs/plans/systemic_world/rollout_flag_decisions_m1.md, docs/guides/feature_flags.md) and its known crashes or ledger gaps. Each arm reports:
- A1 views for sampled bodies;
- A2 metrics against the A2 baseline;
- crash and law-monitor counts;
- tick cost, as a flag (owner 11-30: no engine optimisation).
An arm that crashes is a result: report it with its traceback, and don't patch it inside the trial.

## Out of Scope
- Switching any flag on in main, or any default change. That's W1 and the owner's call.
- Fixing crashes found. Each becomes its own ticket.
- WORLD_BOSS_SPAWN and ACCESS_AUDIT (deferred by the owner's list).

## Acceptance Criteria
- 4 arms run, each under a recorded S9, with run ids and tree shas posted on #1045.
- Per arm: a metric table against the baseline, a crash/monitor table, a tick-cost flag and the A1 views.
- Each flag gets one line (works / crashes / changes nothing visible / changes X), as input to W1.

## Related Tickets
Part A siblings:
- TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME
- TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
- TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT
- TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING
- TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON (uses this evidence)
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1

## Related Docs
- docs/guides/feature_flags.md
- docs/plans/systemic_world/rollout_flag_decisions_m1.md
- brief 7471390157 §6

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/domains/optimization/feature_flags.py (read; flags set per run only)

## Assumptions / Open Questions
- **Question 1 (open, sent to the owner via lead-planner-u24 at 7471428948):** the four groups leave out the records flags ITEM_INSTANCE_HISTORY and ENHANCED_TRACE_EVENTS. The proposal is to switch both ON in every arm, as instruments, checking with a twin that they don't change decisions. The question also asks which group CREATURE_TERRITORY_LIFECYCLE belongs to. The arms wait for the answer.
- Progression flags may crash. Read first.
- Host: every run, including a read-only script that imports src, needs an S9 recorded by lead-planner-u24 first and rpg-planner's HOST GO. Only one heavy job runs at a time, RPG first, and no pytest runs during a measurement run. Every push needs an S10. Part A is scheduled behind M1 item 4 (owner answer 1).

## Durable state, lifecycle and clocks
None on main. Trial outputs are evidence under /mnt/data2/rpg-measure.

## Problem
Every review so far saw a trimmed world. Nobody knows what the 17 off layers do when on.

## Approach
Group trials measured with A1 and A2, one S9 per arm.

## Revert Path
Nothing lands in main; delete nothing without the owner's yes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
