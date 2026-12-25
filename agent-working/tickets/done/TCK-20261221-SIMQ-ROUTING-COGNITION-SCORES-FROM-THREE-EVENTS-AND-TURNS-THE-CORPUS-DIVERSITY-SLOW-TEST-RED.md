---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED
phase: done
date: 2026-12-21
tags: [simulation-quality, corpus, regression]
---

# TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED

## Title
SimQ: simq_routing_test seed 42 COGNITION scores from 2-3 events and turns test_corpus_diversity red on main

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src 1-150; layers 1

## Request Summary
Filed by rpg-planner on 2026-12-21 from ubuntu's drift report (#634 7889428208); status OPEN. The scheduled Slow regression run 50603342732 (main 156536773) has two UNOWNED failures: test_corpus_diversity, simq_routing_test s42 COGNITION, at 500t and 1000t. The R3a CONTROL arm (plain main c06874b56) reproduces both. Both cells sit at min_events (2-3 COGNITION events), and the anchor is no-data while main now scores C (-0.0178). The cause is not bisected. The run predates #1176, so #1176 did not cause them.

## Scope
1. Find which merge first gives this cell 3 COGNITION events. Check the pre-#1174 main first, then the merge range up to 156536773.
2. Decide whether a pillar sitting exactly at min_events is a real score or noise. Make one rule for every pillar, not a case fix for this cell (#1045 7505730069). Write the ruling in docs/simulation_quality/.
3. Apply the ruling. Either re-anchor through tools/test_architecture/simq_reanchor.py after a planner ruling, or fix the scorer's data-sufficiency rule. The corpus test goes green on main.
4. The failing ids are tests.unit.worldassembly.test_corpus_diversity::test_simq_routing_test_seed42_{500t,1000t}_cognition_grade_stability. Under #715 7090968271 they are corpus guards retired at the combined re-anchor (lint pin RETIRED_AT_THE_COMBINED_REANCHOR; known-red owner exemption #1093 7897963334, PR #1186). Removing the retired guards is a valid outcome if Scope 2 rules them noise. Also remove both known-red entries and the exemption pin in tests/unit/tools/test_slow_regression_report.py in the same PR.

## Out of Scope
- The other 29 off-list drift rows in the same report. They go to the first nightly run of TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE.
- test_behavioral_5k (TCK-20261007-BEHAVIORAL-5K-REBASELINE-AFTER-THE-STARVATION-CHAIN-LANDS).

## Acceptance Criteria
1. The ticket names the first merge that moved the cell, or states that the bisect was inconclusive and gives the evidence.
2. The min_events edge rule is written down and applies to every pillar. A unit test covers a pillar at min_events-1, min_events and min_events+1.
3. test_corpus_diversity for simq_routing_test s42 at 500t and 1000t passes on the PR head in CI.

## Related Tickets
- TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE
- TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS (done)

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- none

## Related Code Areas
- src/simulation_quality/ (COGNITION scorer, min_events)
- tests/simulation_quality/ (test_corpus_diversity, fixtures/grade_anchors.json)

## Assumptions / Open Questions
- Is a COGNITION grade from 3 events a real signal? Decided in Scope 2.

## Durable state, lifecycle and clocks
None. Scorer and test fixtures only.

## Problem
A slow corpus test is red on main with no owner. The cell flips between no-data and C at the min_events edge.

## Approach
Bisect the cell, set one edge rule for all pillars, then re-anchor or fix the scorer.

## Revert Path
Revert the PR. The anchors and scorer return to their current state.

## Implementation Notes
Closed by the deletion of the slow score tests (TCK-20261225-THE-SLOW-TESTS-THAT-COMPARE-A-SCORE-GRADE-WITH-ITS-PIN-ARE-DELETED, owner #1093 8052442722 point 2), as agreed by this ticket's owner rpg-planner on 2026-12-25.

## Test Summary
No test was fixed: the two red tests of this ticket were deleted, with their known-red entries and the exemption pin.

## Files Changed

## Completion Summary
Removing the two guards is the outcome Scope 4 allows. Not done: the first merge that moved the score was not searched for (criterion 1), and the `min_events` question is not answered (criterion 2). That question is now one line in TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN. Criterion 3 no longer applies. The routing cognition pins are unchanged and the SimQ nightly still compares them.
