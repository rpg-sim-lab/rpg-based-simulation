---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS

## Title
The grade band tests hold 143 pre-existing reds that main never runs

## Status
DONE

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
Found by the ONE re-anchor's fix round (3f23ec91b, rpg-planner-ubuntu, #634 7774263412; my re-review 7774297594). A data-only compare of every unoffset (k0) run in the sealed re-anchor root against the committed `grade_anchors.json` fails on 145 (key, pillar) pairs over 51 keys. The compare uses `test_grade_within_anchor_band`'s own `_pillar_failures`. Two of the pairs are cell 3 (urban s42 1000t ECONOMY and SURVIVAL), held by the owner until the town-defence ticket lands. The other 143 lie outside the re-anchor's 116 held rows and gave the same verdict on the base fixture c6952a0ca, so the re-anchor introduced none of them.

Readers: the band test (fast list) 96, long_run (slow list) 23, corpus guard + band 12, corpus guard + long_run 7, selfmodel_probe + band 3 (reader unconfirmed), no reader 4 (`urban_political_selfmodel_execution_probe_seed42_200t`). Band and long_run skip unless a calibration report exists, so on main they guard nothing outside CI's slow job. 67 of the 145 carry a `[known ...]` annotation from the test's own override list (tick_budget, watchdog_variance, corrected).

## Scope
1. Data only, from the sealed root `/data/vboxuser/reanchor-held-rows-2` and the artifact `k0_vs_fixture_data_only.tsv` (stored with the re-anchor ticket); no engine run. Split the 143 pairs:
   - known-annotated vs not;
   - check whether the test counts a known-annotated pair as a pass;
   - then group the rest by cause: the merge that moved the pillar (#1133 engage, #1139 held pursuits, earlier), a data-status change, and the tick budget.
2. Check whether the scheduled CI slow job is red on these pairs on main, and since which run.
3. Say which pairs fall on the fantasy-RPG core pillars (COMBAT, PROGRESSION, COGNITION) and whether any of them looks like a regression rather than an anchor that has gone stale.
4. Recommend per group: re-anchor, add a known annotation with its reason, or open a defect ticket. No anchor changes in this ticket.

## Out of Scope
- Any anchor change. Whether any pair is re-anchored, and whether before or after M1, is an owner ask via the lead. The owner approved one re-anchor (#1093 7691408432) of the held rows only.
- Making the band test run on main without a calibration report (a test-architecture question; route to testing-planner if the classification shows it is needed).

## Acceptance Criteria
- A table of the 143 pairs with group, reader, known annotation and recommended action. The counts must sum to 143.
- The CI slow job's state on main for these pairs, with the run ids.
- An owner ask drafted for the lead, listing the re-anchor and known-annotation choices and the M1 or after-M1 timing.

## Related Tickets
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS (the source)
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (cell 3's expiry)
- TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- The re-anchor ticket's `provenance.tsv` and `k0_vs_fixture_data_only.tsv`.

## Related Code Areas
- tests/simulation_quality/test_grade_regression.py (`_pillar_failures`, FAST_ANCHOR_KEYS, SLOW_ANCHOR_KEYS)
- tests/simulation_quality/fixtures/grade_anchors.json
- tools/test_architecture/simq_pillar_compare.py

## Assumptions / Open Questions
- Is a pair with a known annotation counted as a pass by the test? This decides whether the real count is 143 or 76.
- The 3 selfmodel_probe pairs' reader is unconfirmed: that key is in neither key list.

## Durable state, lifecycle and clocks
N/A: test anchors and a measurement artifact, not world state.

## Problem
143 anchored pillars disagree with the current code's unoffset run, and main does not see it because the tests skip without a calibration report.

## Approach
Classify from the stored data first, then ask the owner which pairs to re-anchor and when.

## Revert Path
None needed: this ticket changes no code or anchor.

## Implementation Notes
Data only, 2026-12-16 (rpg-planner dispatch, owner #1093 7774351085). Findings, table and owner ask draft: `agent-working/stored_artifacts/TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS/`. Two points of this ticket's text are corrected there: the slow job is red on none of the rows (the push drift job is, and reports green), and the 4 execution-probe rows do have a reader.

## Test Summary
No test run: data only, no code, test or anchor changed. Table rows 143, group counts sum to 143.

## Files Changed
- `agent-working/stored_artifacts/TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS/` (investigation.md, plan.md, test_plan.md, table.tsv)

## Completion Summary
143 rows: 67 carry a known note that does not make them pass. 100 are visible in CI and turned red at #1133 or #1139; 43 (15 hidden, 28 never run) have no CI history. 27 COMBAT or PROGRESSION rows moved down; no row is shown to be a regression. No anchor changed.
