---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL
phase: open
date: 2026-12-12
tags: [simulation-quality, calibration, corpus]
---

# TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL

## Title
One combined SimQ re-anchor: all 81 run keys and all 11 pillars, SURVIVAL included, measured once on one sha after the pending hunger, meal and weight changes

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P1

## Route
R3

## Estimate
files 10; src 0; layers 2

## Request Summary
Agreed by rpg-planner (content owner) and testing-planner (method owner) on 2026-12-12. Lane B (rpg-implementer-2) ran all 81 keys twice under audit_mode at 55f37f799, and the two reps agree on 81/81. Against `grade_anchors.json`, 264 cells on 70 keys fail the fixture's own check: 210 score tolerance only, 43 ok/no-data flips, 11 grade band. rpg-planner reports that no simulation code differs from main on that branch, so main is expected to show the same; nobody has run main. List: `/mnt/data2/rpg-measure/simq-survival-anchor/1212-181535/report/other_pillar_diffs.txt`.

The 43 flips (counted by testing-planner from that list): 39 ok to no-data (ECONOMY 18, all on 200t keys; COGNITION 9; FACTION 9; AGENCY 2; SOCIAL 1) and 4 no-data to ok (COGNITION 2, FACTION 1, AGENCY 1).

## Scope
1. **Order.** The eating PR, #1107 and steps 2-4 of TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS merge first. Then one measurement on that main, which is also that ticket's step 5 and adds SURVIVAL at overall weight 1.0.
2. **Fallback date 2026-12-20.** If weights steps 2-4 are not merged by then, the measurement runs after the two RPG PRs without them, and a second re-anchor after the weights change is accepted. rpg-planner says by 2026-12-20 which it is.
3. **Measurement** (lane B, rpg-planner's host slot): for every key, the audit_mode pair at offset 0 and the 8 runtime-seed offsets k=1..8, all on one sha.
4. **Method, one rule for all 11 pillars:**
   - All 8 offsets ok, the tolerance covers 3 sd, and the offset-0 run passes against the mean: the anchor is the 8-offset mean, with the grade of the mean.
   - The 8 offsets and the pair all no-data: a no-data anchor.
   - Anything else, including ok and no-data mixed across the offsets: the anchor is the identical offset-0 pair's own status and value, because offset 0 is the run the tests make. The provenance row is flagged seed-dependent, with n_ok and the per-offset grades. It does not refuse the other keys.
   - No new anchor shape and no wider tolerance.
   - Still refused, nothing written: an incomplete set, a run not recorded as audit_mode, a pair that is not identical, or rows from more than one sha.
5. **Tool** (lane B, on branch simq-survival-anchor; testing-planner reviews): `simq_add_pillar` and `simq_reanchor` apply that rule. It replaces the earlier mixed-key refusal and unruled-row exit.
6. **Causes** (rpg-planner, by group, in writing, before the run): event counts are read from the existing 55f37f799 outputs first, ECONOMY before the rest. `min_events` is 3, so a flip can be the loss of one or two events. PROGRESSION C to A cites the owner's 2026-12-09 trace item for the cognition milestone, not "intended". A row with no cause keeps its old anchor and gets an owner (baseline_change_policy.md rules 4 and 5).
7. **Known reds:** each `slow_known_reds.yaml` entry on a re-anchored row is retired if its test passes, or re-dated with a reason. If this will not merge by about 2026-12-28, testing-planner re-dates the entries that expire on 2026-12-31 separately.

## Out of Scope
- Balance tuning, and any change to event weights or to `min_events`.
- The rpg gate baselines.
- Fixing a cause that turns out to be a defect: that gets its own ticket, and its rows stay held.

## Acceptance Criteria
- Every one of the 81 keys has an anchor for all 11 pillars, all measured on one sha, or a named held row with an owner.
- A before/after provenance table is committed for every changed row, with the sha, the run ids, the seed-dependent flag and the cited cause.
- rpg-planner's written ruling by group is cited in the ticket before the fixture is committed.
- Tool tests cover the mean case, the all-no-data case, the mixed case (pair value, flagged, other keys still written), a tolerance under 3 sd, an offset 0 that fails against the mean, and each refusal.
- All readers of `grade_anchors.json` are run, including the slow ones, and pass or are owned by a dated known-red entry.
- Each linked drift ticket is closed or updated with the rows it still owns.

## Related Tickets
- TCK-20261212-SIMQ-SURVIVAL-ANCHOR-AND-OVERALL-WEIGHT (lane B; the tool and the SURVIVAL weight)
- TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS (steps 2-4 first; this run is its step 5)
- TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS
- TCK-20261117-THE-SLOW-CORPUS-GRADE-PINS-ARE-STALE-ON-MAIN
- TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED
- TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED
- TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN (done; the 8-offset method)

## Related Docs
- docs/plans/test_architecture/reference/baseline_change_policy.md
- docs/testing/regression_policy.md
- docs/simulation_quality/quality_scoring_contract.md

## Related Stored Artifacts
- TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN

## Related Code Areas
- tests/simulation_quality/fixtures/grade_anchors.json
- tools/test_architecture/simq_reanchor.py, simq_pillar_compare.py, simq_audit_rows.py, slow_known_reds.yaml
- tests/unit/worldassembly/test_corpus_diversity.py, tests/simulation_quality/test_grade_regression.py

## Assumptions / Open Questions
- Host time and disk for 81 keys times 10 runs are not estimated here; lane B states both before asking for the slot.
- urban_political_seed123_1000t SOCIAL and ECONOMY are grade-only in their corpus test (owner #1045 7575053885, that row only). That test shape stays.

## Durable state, lifecycle and clocks
None: a test fixture and test tools only.

## Problem
The committed grade anchors no longer describe what the simulation scores, so the check cannot tell a new regression from old drift. Several pending changes would move the scores again.

## Approach
Wait for the known score-moving changes, measure once on one sha, and move only rows with a cited cause.

## Revert Path
Revert the fixture commit; no simulation code changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
