---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES

## Title
Subjects choose food (nodes, carcasses, paid food buildings) from their own known places (M1 item 4, slice S2a)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Slice S2a of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY: the food readers stop reading the true map and read `known_place_of` (the subject's own `SpatialMemory.known_places`), with a usability filter at the reader. Dispatched by rpg-planner; plan v6 d677db2c6decb09efac231fa3506c7f88517c9df329741a52b78f0a422152bf1 (designer PASS); reading rules R1-R5 pre-registered at #1045 7486155342.

## Scope
- `known_place_of` and its reader filter in src/engine/known_places.py (diet for nodes and carcasses; can_use_inn_meal + keeps_coin for paid food buildings; skips gone/depleted).
- 3a-i nodes: opening_steps._forage_step, scorers.HarvestScorer choice (nearest_resource_node), scorers.py:35 continuation, world_systems/intake.py:58, adventure_scorer.py:169 (known places only; kind from the record; depletion from seen_state). HOLD: intelligence.py:1005/:1130 until A4 (#1084) merges and main is merged in.
- 3a-ii carcasses: opening_steps._scavenge_step.
- b3 paid food: work_shift.nearest_inn / inn_in_reach at the one definition (all callers follow), meal_position_after takes the subject.
- NO_KNOWN_WAY (home range first, else wander), the F8 liveness measure, the carcass report, the hunger rows chain (own-job, S9 first).

## Out of Scope
S2b (money and town readers, recheck window, the <= recheck/2 check), S3 (leads), a charge fraction on KnownPlace (follow-up if the GATHER_RESOURCE reach count > 0), any test-expectation or pin change without an owner ask.

## Acceptance Criteria
1. Each moved reader picks a known place over the true map; a body that knows none gets "none" (unit test per family; the knows-no-inn test on all paths, five assertions).
2. F8 = 0 (hard). The 11-19 hunger rows and starvation per world, base vs fix, in a plain table at the top of the S10 (R4); starvation from unknown food reported (R1); carcass report (R2); tick cost flagged (R5).
3. F1 allowlist shrinks by the moved food sites; F4 bound K x carcass-leaving kinds stated.
4. Disclosures: (a) a body knowing no inn has no WORK_SHIFT way; (b) adventure depletion 1.0 where no fraction is recorded, with the GATHER_RESOURCE reach count.

## Related Tickets
TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (parent), TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES (S1, PR #1081).

## Related Docs
docs/plans/systemic_world/m1_kernel_spec_items_2_6.md; docs/world_rules/life-body/survival-needs.md (SURV-06, KNOW-05); docs/mechanics/04_strategic_cognition.md; /mnt/data2/rpg-measure/known-places/s2a_plan_v6.md.

## Related Stored Artifacts
None yet (staging only).

## Related Code Areas
src/engine/known_places.py, src/engine/work_shift.py, src/ai/goals/{opening_steps,scorers,ways,adventure_scorer}.py, src/systems/world_systems/intake.py, src/engine/building_arrival.py.

## Assumptions / Open Questions
- Open (asked of rpg-planner 12-07): how seen_state encodes gone/depleted without a new typed field (proposal: food_visible/open false).
- Testing's SINGLE-TRIAL AC5 re-anchors simq pillar rows (FLW/urban SOCIAL, FE/marches NARRATIVE, FLW COMBAT) to an 8-seed mean. Whichever of AC5 and S2a lands second re-anchors against the other (rpg-planner / testing-planner, 2026-12-09).
- AC3/AC5 re-anchor (owner #1045 7539158794): whichever of S2a and testing's AC5 lands second re-anchors the 6 simq pillar rows to the 8-seed mean on its own head.
- Owner 3a (#1045 7554390201): all 17 re-anchored pillar rows kept; the cognition milestone traces why PROGRESSION rose (C/B→A) under S2a.

## Durable state, lifecycle and clocks
No new durable field proposed; reads SpatialMemory.known_places (S1). Writer changes (if approved) only change existing PlaceSign values.

## Implementation Notes
Written at open; updated as work lands.
- 2026-12-07 measure additions: the R2 carcass report counts `carcass:unknown` keys per gate world (settles the stale event_shapers.py:1349 comment); the known-inn "building no longer stands" filter is counted per gate world (follow-up if > 0); the GATHER_RESOURCE reach count at adventure_scorer.py:169 (follow-up charge-fraction ticket if > 0). Details: staging plan.md.
- Designer rulings on gone / depleted / diet (node open = harvestable now, carcass sign, gone removal, usability from the key) and on nearest_inn (subject required, no whole-map selection) are in plan.md.

- **Defect found and fixed in this ticket (honest mark, designer ruling c8261970, lead ask 7526380663):** before commit f02484602 a proximity mark was written on EVERY tick, with no perception condition, so a body passing within the mark distance of a cell between its place-perception ticks marked a cell it never looked at. `marks_for` now takes `perceived_now` (keyword-required) and `KnownPlacesPhase` passes the body's own place-perception tick. With cells 8 and marks 2 (owner #1045 7526201432) and the load check side + mark <= 10, a mark means the body perceived the cell; MISSED_IN_SWEPT_CELL "unexplained" is the hard bar at 0.

## Test Summary
Written at close 2026-12-09 (labels: executed = run on the host under the cited S9; inspected = read only).
- Final targeted run, S9 #1045 7551635837 (executed, on a fresh archive of the head): U6 and U7 re-records rc 0; T1 touched tests 119 passed, 1 failed (my own new twin test, a verdict-is-a-method slip, fixed in 42d59a443); T2 readers 200 passed, 1 failed (the four-guard row of the removed known red, owner 3b); T3 extractor file 12 passed (both second-hash-seed tests); T4 corpus 6 failed, 26 passed (the 6 also fail on main, corpus baseline: 8 failed on main, executed).
- Rerun, S9 #1045 7554460042 (executed, head a1b996e95, kit s2a_rerun_t1t2_v1.sh sha 7b861720): T1 rc 0, 120 passed, 2 skipped; T2 rc 0, 201 passed, 64 skipped, 18 deselected; both junit 0 failures and 0 errors (planner-verified).
- Earlier sweeps (v8, v9.1) and owner trials (v2, v3) are recorded on #1045 under their own S9 ids; their reds are the items T1-T6 and U1-U7 below.
- Test edits and pins (each owner-approved on #1045, ids in the commit subjects): T1-T6 and U1-U5 fixture or pin edits, U6 event-extractor fixture re-record, U7 anchors re-anchor of 17 pillar rows (all kept, 7554390201) and removal of three known reds, 3b four-guard row.
- Not run: the full tests tree (value-change scope) is the S10 / CI lane's.

## Files Changed
69 files, +3454/-501 against main dbc85699c (82 commits): 19 src files (new src/engine/search_cells.py; known_places, intelligence, scorers, opening_steps, perception gate and settings among them), perception_settings.yaml, mechanics ch.04, parity ledger strategic_cognition.yaml, intentional_divergences.md, tools/test_architecture/slow_known_reds.yaml, 42 test and fixture files, and the ticket and staging artifacts.

## Completion Summary
Subjects choose food from their own known places, with the SEARCH cell sweep (cell 8, mark 2.0, look-wait 3). Tested at head a1b996e95 (T1+T2 rerun, S9 #1045 7554460042); the registry text followed in eeff01cad with every test edit and pin owner-approved on #1045; TOO_DARK ruling (a) was reverted. Known limits: the harvesting project of an unknown or not-open node ends COMPLETED (defect filed separately); the PROGRESSION rise (C/B to A) under S2a is for the cognition milestone to trace (owner 3a, 7554390201). Not pushed; the S10 goes to the lead.

## Problem
Subjects chose food (nodes, carcasses, paid food buildings) by reading the true map, not what they know, so they walked straight to food they had never perceived.

## Approach
The food readers read `known_place_of` (the subject's own known places) with a usability filter. A body that knows no food place runs the SEARCH cell sweep (cell 8 tiles, mark 2.0, look-wait 3). Test fixtures and pins were adjusted on owner asks recorded on #1045.

## Revert Path
Revert the PR as a squash: the src change is self-contained (the new `src/engine/search_cells.py` plus the reader edits), and the fixture, anchor and known-red edits revert with it. The signal that it works is the per-day hunger rows and the S9 runs 7551635837 and 7554460042.
