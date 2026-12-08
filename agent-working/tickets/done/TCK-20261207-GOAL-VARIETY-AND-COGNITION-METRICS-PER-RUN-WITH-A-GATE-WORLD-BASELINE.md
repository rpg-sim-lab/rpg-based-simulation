---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE

## Title
Goal-variety and cognition metrics are computed per run and recorded as a gate-world baseline

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Cognition part A2, on lane B after A1. Brief §2's measures become repeatable per-run metrics, and a baseline is recorded on the 3 gate worlds. That baseline feeds design B7 (success measures and targets) and the A3 trials.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
1. Metrics per run, built on A1's reader:
   - time share per goal kind;
   - survival vs ambition share (the classification table goes in the plan, for designer review);
   - distinct goal kinds per body, and bodies holding a single kind;
   - directive kinds and their counts;
   - beliefs per body, and known facts per body;
   - within-kind divergence (attributes, aptitudes, personality, goal mix).
2. A JSON summary plus a short md report per run.
3. (Moved to TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS, filed at 5d1cab3b5 on rpg-planner-tickets-11; rpg-planner ruling 2026-12-07.) The baseline on the 3 gate worlds is not part of this ticket.
4. testing-planner gets an fyi about a CI-reported form later. Not built here.

## Out of Scope
- Targets or pass lines. Those are B7, the owner's.
- Behaviour change.
- A CI gate.

## Acceptance Criteria
- Metrics reproduce brief §2's FLW s42 numbers on the same replay: stabilize 39%, no goal 14%, 15 of 63 single-goal bodies, and directives "group objective" 16,351 and avenge 2. Differences are explained.
- (Moved to TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS, filed at 5d1cab3b5.) The 3-world baseline is not claimed here.
- Tests on a real-chunk fixture.

## Related Tickets
Part A siblings:
- TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME
- TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
- TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT
- TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING

## Related Docs
- docs/plans/systemic_world/roadmap.md §12.3
- brief 7471390157 §2 and §4 B7

## Related Stored Artifacts
- /mnt/data2/rpg-measure/lead-u24/entity_lives/stats.py, survey.py, cog.py

## Related Code Areas
- tools/rpg_measure/

## Assumptions / Open Questions
- How to split survival from ambition is a classification choice; the designer reviews it.
- Host: every run, including a read-only script that imports src, needs an S9 recorded by lead-planner-u24 first and rpg-planner's HOST GO. Only one heavy job runs at a time, RPG first, and no pytest runs during a measurement run. Every push needs an S10. Part A is scheduled behind M1 item 4 (owner answer 1).

## Durable state, lifecycle and clocks
None. Report files only.

## Problem
Goal variety is measured by hand once. There is no repeatable number to compare trials or later cognition work against.

## Approach
Compute from A1's reader, then baseline the gate worlds.

## Revert Path
Revert the commit; baseline files are evidence only.

## Implementation Notes
- `tools/rpg_measure/cognition_metrics.py` (standard library only, nothing from `src`) plus the class data file `goal_classes.json`, a draft for rpg-designer review.
- Goal time is the project a body holds. In the replay a `null` field means unchanged and `""` clears the current project. Movement purpose is a separate, labelled table; brief section 2 measured that, not goal time.
- Found on the held FLW s42 replay: 17 `quest` projects were created and none was ever current. Filed by rpg-planner as TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT.
- Also found: a party follower holds its leader's objective kind as its project kind. Filed as TCK-20261207-A-PARTY-FOLLOWER-HOLDS-ITS-LEADERS-OBJECTIVE-FOR-ALMOST-THE-WHOLE-RUN.
- After the first static run, four over-complex functions were split and two mypy faults fixed. The report files are byte-identical before and after on the held replay.

## Test Summary
- On head 0b6e6fb77: tests/tools/test_cognition_metrics.py and test_three_view_review.py, 32 passed. Import contracts 17 kept (src only, on d54cc49db). mypy gate and code-health ratchet OK; both scan src only.
- Tool file: ruff check clean, mypy clean. Acceptance: cognition_metrics.json and .md byte-identical (cmp) to the pre-split run on the FLW s42 5000-tick replay.
- Known gap: complexipy gives `compute` 19 against the limit of 15; splitting stopped there.
- Known gap: the test file has 49 ruff annotation/docstring findings, the same classes as the merged test_three_view_review.py; it is not clean.
- Known gap: `ruff format --check` would reformat both files (information only; the repo adopts no formatter).

## Files Changed
- tools/rpg_measure/cognition_metrics.py, tools/rpg_measure/goal_classes.json, tools/rpg_measure/README.md
- tests/tools/test_cognition_metrics.py
- this ticket and its stored artifacts

## Completion Summary
Done 2026-12-07, as the tool only. A read-only tool gives per-run goal and cognition metrics from a saved replay. The 3-world baseline moved to its own ticket. The numbers describe one replay (one world, seed and length); party-follow ticks are identified by kind string only, not checked against a recruitment contract or group.
