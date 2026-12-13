---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL
phase: done
date: 2026-12-12
tags: [simulation-quality, calibration, corpus]
---

# TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL

## Title
One combined SimQ re-anchor: all 81 run keys and all 11 pillars, SURVIVAL included, measured once on one sha after the pending hunger and meal changes

## Status
DONE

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
1. **Order** (final, rpg-planner, 2026-12-12). Lane B's calibration PR (TCK-20261212-SIMQ-CALIBRATION-NEVER-SCORES-SURVIVAL; #1110, merged 0a51130c1), then the eating PR (#1109), then #1107, then one measurement on that main. The calibration PR comes first because `tools/calibrate_simq.py` builds a hand-written list of ten scorers, so no calibration run scores SURVIVAL today (rpg-planner). It adds SURVIVAL at overall weight 1.0.
2. **Not waited for:** the weights step of TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS (merged since as #1112; its formula moved no score at the switch: 0 of 459 graded cells in lane B's replay), and the M1 day/night score factor, which waits for owner answers and will need its own re-anchor. rpg-planner warns by 2026-12-28 if this slips.
3. **Measurement** (lane B, rpg-planner's host slot): for every key, the audit_mode pair at offset 0 and the 8 runtime-seed offsets k=1..8, all on one sha.
4. **Method, one rule for all 11 pillars:**
   - All 8 offsets ok, the tolerance covers 3 sd, and the offset-0 run passes against the mean: the anchor is the 8-offset mean, with the grade of the mean.
   - The 8 offsets and the pair all no-data: a no-data anchor.
   - Anything else, including ok and no-data mixed across the offsets: the anchor is the identical offset-0 pair's own status and value, because offset 0 is the run the tests make. The provenance row is flagged seed-dependent, with n_ok and the per-offset grades. It does not refuse the other keys.
   - No new anchor shape and no wider tolerance.
   - Still refused, nothing written: an incomplete set, a run not recorded as audit_mode, a pair that is not identical, or rows from more than one sha.
5. **Tool** (lane B, on branch simq-combined-reanchor; testing-planner reviews): `simq_reanchor --combined` (`tools/test_architecture/simq_combined_reanchor.py`) applies that rule. It replaces the earlier mixed-key refusal and unruled-row exit.
6. **Causes** (rpg-planner, by group, in writing, before the run): starting from the dated drift table (see Implementation Notes), ECONOMY before the rest. `min_events` is 3, so a flip can be the loss of one or two events. PROGRESSION C to A cites the owner's 2026-12-09 trace item for the cognition milestone, not "intended". A row with no cause keeps its old anchor and gets an owner (baseline_change_policy.md rules 4 and 5).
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
- TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS (not waited for; moves no score at its switch)
- TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS
- TCK-20261117-THE-SLOW-CORPUS-GRADE-PINS-ARE-STALE-ON-MAIN
- TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED
- TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED
- TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK (owns the frontier_extended s123 200t known red)
- TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN (done; the 8-offset method)

## Related Docs
- docs/plans/test_architecture/reference/baseline_change_policy.md
- docs/testing/regression_policy.md
- docs/simulation_quality/quality_scoring_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL/ (plan, investigation, test_plan, provenance.tsv, dating_rulings.tsv, dating_crossings.tsv, drift_rulings.tsv)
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

`tests/simulation_quality/fixtures/grade_anchors.json:1`: the defect is in the recorded values of this file, not in a line of code.

## Approach
Wait for the known score-moving changes, measure once on one sha, and move only rows with a cited cause.

## Revert Path
Revert the fixture commit; no simulation code changes.

## Implementation Notes
- 2026-12-12, dated drift table (testing-planner, read from CI logs, nothing run): `/mnt/data2/rpg-measure/simq-survival-anchor/ci-drift-dates-1212/` (README.md, drift_dates.tsv, drift_value_history.tsv, scripts, raw logs). The source is the job "SimQ grade-anchor drift (informational)", which runs SimQ under audit_mode on pushes to main; 173 logs from cb4f95015 (#747) to eb424007a. Of the 264 drifting cells, 204 are dated to one commit each, 52 are on 1000t and 2000t keys the job does not run, and 8 were already out at #747. Control: the newest log equals lane B's 55f37f799 rows on all 630 cells of the ten existing pillars. A date names the commit after which a value moved, not its cause.
- 2026-12-12, rpg-planner's group rulings (the owner of the values), applied per cell in `drift_rulings.tsv` beside the drift table:
  1. Dated cells whose pillar still has data: ACCEPTED, cause = the commit (158 cells); 13 more are under ruling 3. An owner item that already covers a row stays cited too: PROGRESSION C to A, the caravan road, the levelling pace.
  2. Lost-data cells: ACCEPTED where #1072, the scorer correction, took the events (hero_guild_routing s42 and s123 500t, simq_routing s123 500t, urban_political s456 500t, and hero_guild_routing s42 1000t, all COGNITION) and where the old count was 3 to 5 (16 cells together).
  3. ACCEPTED after lane B's event-type run (31 cells; `/mnt/data2/rpg-measure/simq-survival-anchor/1212-181535/report/dating_pairs_reading.md`):
     - ECONOMY at #1087 (16 lost-data and 12 that kept data). Fewer harvests in the first ticks, because bodies harvest only places they know. Intended direction, size not predicted. It is an early-run effect: the same worlds show 6 to 27 events at 500t, 30 to 78 at 1000t and 150 at 2000t.
     - quest_dense_frontier SOCIAL at #996 (2). A side effect. In s42 cooperation_event goes 49 to 0 and commitment_abandoned 1 to 0: one body no longer repeats a help request after abandoning a commitment (that cause is inferred). s456 is accepted on the same commit and was not read itself.
     - frontier_living_world s42 200t COGNITION at #1024 (1). All 90 lost events are decision_divergence_detected, still counted every tick at that commit (the defect #1072 fixed later), so the old level was inflated. The remaining fall is #1024's intended effect: no reaction to threats a body cannot perceive.
  4. NOT DATED: 51 more cells on 1000t and 2000t keys, and 8 already out at #747. A long key takes its shorter sibling's cause only when the same world, seed and pillar moved the same way. The rest keep the old anchor, owner rpg-planner, until it rules after the run.

- 2026-12-13, measurement: one sha, f2c89cdaf, audit_mode. 81 keys as identical offset-0 pairs (162 rows) and 8 runtime-seed offsets (648 rows), controls ok in every shard.
- 2026-12-13, rpg-planner's ruling on the dry table: the in-band cells, the moved cells with a drift cause and the added SURVIVAL cells are accepted; the cells with no cause are dated before anything is applied; SURVIVAL counts in the overall score at 1.0 in this change.
- 2026-12-13, dating: 59 held cells against the old anchor on up to 22 trees. 22 crossed the old band once, 31 two or more times, 6 never pass on a measured tree. The counts are lower bounds (only listed trees were run). Two of the trees (da05ff465, 3597c08d3) predate the run-determinism record: their runs passed `--audit-mode` but record no audit state.
- 2026-12-13, rpg-planner accepted all 59 cells with its cause wording (`dating_rulings.tsv`), then read and accepted the ruled fixture and the test changes.
- Rows (891): 544 in band, 264 moved, 81 added, 2 held. 55 seed-dependent. 39 cells lose data (ECONOMY 18, COGNITION 9, FACTION 9, AGENCY 2, SOCIAL 1).
- **Held rows, owner rpg-planner:** `urban_political_seed123_500t` SOCIAL and `urban_political_seed42_1000t` ECONOMY keep their old anchors: offset 0 still passes the old anchor and only the new 8-offset mean is outside it. Follow-up: re-measure both after the day/night PR merges.
- Ruled fixture sha256 `16eae2bb3bbd8cb326c5a7b3d8d5f83ef87d680658216f4217de4f34a283b520`, byte-identical to the tool output.
- SURVIVAL `overall_weight` 0.0 to 1.0 (`config/simulation_quality/pillars.yaml`). One run key, `unit_information_density_seed42_200t`, loses its overall grade (5 pillars with data of 10 becomes 5 of 11).
- Main moved to f737a204d (#1113) after the measured sha. testing-planner compared CI's grade-anchor job log on f737a204d with the pair rows: 63 keys, 693 cells, none differ in grade, score or event count. The 18 long keys are not in that job.

## Test Summary
- On f0411e3ce (`/mnt/data2/rpg-measure/simq-reanchor-kit/readers-1213-082809`): mypy gate rc 0, code-health OK, fast readers 982 passed / 63 skipped / 2 failed, slow readers 8 passed / 21 skipped, corpus slow isolated 1 passed.
- The 2 failures followed from the eleventh pillar (a 10-pillar assert; a test that used SURVIVAL as its zero-weight example). Both fixed; the zero-weight rule is tested on a copy of the pillar table.
- On 134704c92: test_grade_regression, test_survival_pillar and test_slow_regression_report, 128 passed / 64 skipped. No second full reader run (rpg-planner): fixture and config are unchanged since f0411e3ce.
- Known reds: the 8 `test_corpus_diversity` entries that passed are retired; no reader is red under a remaining entry.

## Files Changed
- tests/simulation_quality/fixtures/grade_anchors.json
- config/simulation_quality/pillars.yaml
- tools/test_architecture/simq_combined_reanchor.py, simq_reanchor.py, slow_known_reds.yaml
- tests/unit/tools/test_simq_combined_reanchor.py, test_slow_regression_report.py
- tests/simulation_quality/test_grade_regression.py, test_survival_pillar.py, test_weights.py
- docs/plans/test_architecture/reference/baseline_change_policy.md, docs/simulation_quality/quality_scoring_contract.md, docs/guides/simulation_quality.md

## Completion Summary
All 81 keys carry an anchor for all eleven pillars, measured on f2c89cdaf, except 2 named held rows owned by rpg-planner. SURVIVAL is anchored and counts in the overall score. The linked drift tickets carry a dated note; closing any of them stays with rpg-planner.
