---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-FOUR-STALE-URBAN-POLITICAL-SIMQ-ANCHORS-MOVE-TO-THEIR-MAIN-EIGHT-OFFSET-MEAN
phase: done
date: 2026-12-22
tags: [testing, corpus, calibration]
---

# TCK-20261222-FOUR-STALE-URBAN-POLITICAL-SIMQ-ANCHORS-MOVE-TO-THEIR-MAIN-EIGHT-OFFSET-MEAN

## Title
Four stale urban_political SimQ anchors move to main's own 8-offset mean

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
rpg-planner's review of #1206 (issuecomment 7936252221, blocking item 1) takes four SimQ anchor re-pins out of that behaviour PR: an anchor that is stale on main is corrected on main, in its own fixture-only change, so the behaviour PR shows only what it moves. This ticket does that and merges before #1206.

## Scope
- Four scores in `tests/simulation_quality/fixtures/grade_anchors.json`: urban_political seed42_1000t PROGRESSION, seed42_2000t PROGRESSION, seed456_1000t COMBAT and seed456_1000t NARRATIVE, each to main's mean over runtime-seed offsets k = 1..8.
- The eight values per row in `provenance.tsv`.

## Out of Scope
- Any other row, any grade, any tolerance or guard shape.
- Any src, data or config change, and any new measurement.

## Acceptance Criteria
- [x] Only those four scores change; no grade changes.
- [x] Each new score equals the mean of the eight listed main values.
- [x] main's own k0 value and #1206's k0 value sit inside every new band.
- [x] The tolerance-against-spread limit is stated per row.

## Related Tickets
- TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH (#1206, where the rows were measured)
- TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN (same method)

## Related Docs
- docs/testing/regression_policy.md section 11b
- docs/plans/test_architecture/reference/baseline_change_policy.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261222-FOUR-STALE-URBAN-POLITICAL-SIMQ-ANCHORS-MOVE-TO-THEIR-MAIN-EIGHT-OFFSET-MEAN/provenance.tsv

## Related Code Areas
- tests/simulation_quality/fixtures/grade_anchors.json
- tools/test_architecture/simq_reanchor.py (used, not changed)

## Assumptions / Open Questions
- The values were measured at main 49e3302ab and are used at 0b27ceafc. 49e3302ab to 40516c415 changes 10 files under src, data and config (#1192, observation only); the k0 runs of seed42_1000t and seed456_1000t were identical on both commits (end state hash and fingerprint). seed42_2000t was not re-run. 40516c415 to 0b27ceafc changes nothing under src, data, config or tests/simulation_quality.

## Durable state, lifecycle and clocks
None. A test fixture only.

## Problem
The four anchors (tests/simulation_quality/fixtures/grade_anchors.json:980, :1067, :1095, :3497) sit well off the centre of main's own spread, so a single run that lands on the far side of the mean leaves the band without any behaviour change. main's k0 run is inside the old bands today, so main is not red; the run on #1206 was not.

| row | old anchor | main mean k1..k8 | old anchor below mean by |
|---|---|---|---|
| seed42_1000t PROGRESSION | 0.7948 | 0.9631 | 0.168 |
| seed42_2000t PROGRESSION | 0.7948 | 0.8958 | 0.101 |
| seed456_1000t COMBAT | 0.0717 | 0.1455 | 0.074 |
| seed456_1000t NARRATIVE | 0.6227 | 0.8208 | 0.198 |

## Approach
`simq_reanchor --spread-rows` with the four `--pillar` rows, on the CONTROL rows already measured for #1206. The tool sets only the named rows and reads the grade off the mean.

## Revert Path
Revert the PR; the four old scores return.

## Implementation Notes
The eight main values per row (k = 1..8):

| row | k1 | k2 | k3 | k4 | k5 | k6 | k7 | k8 |
|---|---|---|---|---|---|---|---|---|
| seed42_1000t PROGRESSION | 1.3525 | 0.7715 | 1.2908 | 0.9797 | 0.9797 | 0.5514 | 0.9831 | 0.7958 |
| seed42_2000t PROGRESSION | 1.3525 | 0.7715 | 1.2908 | 0.6224 | 0.6147 | 0.7354 | 0.9831 | 0.7958 |
| seed456_1000t COMBAT | 0.1470 | 0.1808 | 0.1331 | 0.1045 | 0.0541 | 0.1902 | 0.1615 | 0.1925 |
| seed456_1000t NARRATIVE | 0.8538 | 1.1651 | 0.8418 | 0.5587 | 0.4329 | 0.8269 | 1.0396 | 0.8479 |

New anchors, with today's tolerance rule max(0.05, 0.2 * score):

| row | new anchor | sd | tolerance | tolerance in sd | main k0 | #1206 k0 |
|---|---|---|---|---|---|---|
| seed42_1000t PROGRESSION | A 0.9631 | 0.2657 | 0.1926 | 0.72 | 0.8447 in | 0.9990 in |
| seed42_2000t PROGRESSION | A 0.8958 | 0.2871 | 0.1792 | 0.62 | 0.7924 in | 0.9990 in |
| seed456_1000t COMBAT | B 0.1455 | 0.0477 | 0.0500 | 1.05 | 0.1195 in | 0.1565 in |
| seed456_1000t NARRATIVE | A 0.8208 | 0.2354 | 0.1642 | 0.70 | 0.6776 in | 0.8196 in |

Limit: the tolerances cover 0.62 to 1.05 sd, far short of 3 sd, so a single run can still leave a band by chance (three of the four rows are under 1 sd). The tolerance rule is not changed here; rpg-planner has that finding (#634 7918399847).

#1203 also edits grade_anchors.json: its seed42_1000t SOCIAL row is four lines below this change's PROGRESSION row, so the second PR to merge may see a text conflict and re-checks these rows.

## Test Summary
- Scoped, not slow: the 9 fast readers of the fixture plus test_simq_reanchor: 262 passed, 64 skipped, 18 deselected. The skips are test_grade_regression rows whose data/calibration reports are not on this host, so the band test itself did not run here; the k0 checks in the table above are arithmetic on recorded runs.
- No simulation was run for this ticket.
- Known gap: the slow corpus tests were not run; by grep, the only one on these run keys (seed42_1000t) does not read a changed row.

## Files Changed
- tests/simulation_quality/fixtures/grade_anchors.json (four scores)
- agent-working/stored_artifacts/TCK-20261222-FOUR-STALE-URBAN-POLITICAL-SIMQ-ANCHORS-MOVE-TO-THEIR-MAIN-EIGHT-OFFSET-MEAN/provenance.tsv

## Completion Summary
The four rows now hold main's own 8-offset mean. No grade, tolerance or other row changed.
