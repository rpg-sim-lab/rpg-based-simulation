---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS

## Title
One re-anchor of the 103 held SimQ rows (81 FACTION + 22 score/no-score flips), after the offsets and min_events tickets land

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P1

## Route
R2

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner #1093 7691408432 (amends 7690021739): the 103 held rows stay at their committed anchors until both the offsets ticket and min_events land, then ONE re-anchor. Inputs, all owner-approved:
- The recording rules from TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS (#1131): keep k1..k8 and the mean; each one-outcome cell is ONE observation ("1 outcome in 8") with no spread claim; multi-outcome cells keep their distribution plus scored and distinct counts. Owner approval: #1093 7695290727.
- min_events stays 3; measured straddling cells get the typed "at_the_line" status, with a report-only list on every compare (TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS). Owner approval: #1093 7695079193.

## Scope
1. Measure the 103 cells (offset 0 + k1..k8) on the main that holds #1128 and the min_events change. Do not reuse the pre-#1128 FACTION rows.
2. Record them by the rules above; re-derive at_the_line from this measurement.
3. Commit the anchors in one change, with a provenance table.
4. (rpg-planner 2026-12-15, lead finding on Slow regression run 49472608145, b18564299) The same measurement also covers the @slow corpus guards in tests/unit/worldassembly/test_corpus_diversity.py that read grade_anchors.json and are UNOWNED red on main. Under owner #715 7090968271, these retired corpus guards cannot get known-red entries. The guards:
   - hero_guild_routing_seed42_1000t COGNITION (already one of the 103 held rows, as a flip);
   - frontier_extended_seed123_200t COMBAT, PROGRESSION and NARRATIVE;
   - frontier_living_world_seed123_200t COMBAT and NARRATIVE;
   - frontier_marches_seed42_200t NARRATIVE;
   - urban_political_seed42_1000t SOCIAL.
   The last four keys failed on 0d1171961, passed on 8701f6b36 and failed on b18564299. For each of their cells, name the cause and record the k1..k8 distribution, not one point.

## Out of Scope
- Perturbing the start (TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED).
- Any anchor outside the 103 held rows, except the corpus-guard cells named in Scope 4.

## Acceptance Criteria
- All 103 rows are re-anchored once, each with its recording-rule label, and the at_the_line set is re-derived and listed.
- The grade-anchor drift check is green on the merge head.
- The PR cites owner #1093 7691408432, 7695290727, 7695079193 and 7740267040.
- The 5 #1139 cells are re-anchored or HELD as the closed trace ticket recommends.
- Every Scope 4 guard cell has a named cause and is either re-anchored or HELD, and test_corpus_diversity's slow guards are green on the merge head or each remaining red has an owner. Before commit, the owner (via the lead) rules on re-anchoring those non-held cells, because moving a failing guard's anchor lets a failing state pass.

## Related Tickets
- TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE (precondition, owner #1093 7740267040)
- TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
- TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD (done; held the rows)
- TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS (#1128)
- TCK-20261117-THE-SLOW-CORPUS-GRADE-PINS-ARE-STALE-ON-MAIN (urban_political s42 1000t SOCIAL and hero_guild COGNITION are on its list; this re-anchor settles those pins there)
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (moves urban42_1000t SOCIAL 43.0 to 26.4 in q44; measure after it merges)

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- Stored artifacts of the offsets ticket (held_join.tsv) and the #1125 ticket (provenance.tsv, held_22.tsv).

## Related Code Areas
- config/simulation_quality/, tools/calibrate_simq.py

## Assumptions / Open Questions
- Blocked on min_events landing. (rpg-planner 2026-12-16: min_events landed as #1134 8701f6b36, and the trace precondition below closed with #1140 af9356a6c.)
- PRECONDITION (owner #1093 7740267040, 2026-12-15): TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE closes first. Its per-cell re-anchor-or-HOLD recommendation decides these 5 cells: urban s123 500t COMBAT and PROGRESSION, urban s42 1000t ECONOMY and SURVIVAL, crowded s123 200t COMBAT. None of them is pinned before it closes.
- (rpg-planner 2026-12-14, from lane A's min_events review) at_the_line applies only to the 11 cells listed with #1093 7695079193 (counts.out dd580764), as data next to the fixture. Any other straddling cell found by this re-anchor stays HELD, and each held cell goes to the owner via the lead before commit. A large value change on a listed cell is ruled row by row here.
- (rpg-planner 2026-12-15) Scope 4 causes come from the ubuntu corpus-guard flip measurement (kit 0356c21bb, results #634 7739324551, seal SHA256SUMS f30862f9). It ran 20/20 cells with 0 VOID.
  - The two arms on b18564299 are identical, so there is no same-commit flip, host effect or hash-seed effect.
  - The live values are identical at 0d1171961 and 8701f6b36. Arm A fails only on its older anchors.
  - All 5 keys shift at b18564299. The only change from 8701f6b36 to b18564299 is #1133 (engage), so #1133 is the cause for FE123 COMBAT/PROGRESSION/NARRATIVE, FLW123 COMBAT/NARRATIVE, FM42 NARRATIVE and URB42K SOCIAL. #1133 did not re-pin them because the slow guards were not in its kit.
  - HG42 COGNITION fails "pillar gained data" in every arm, a held-row flip (live C -0.0202 at b18564299).
  - CI job 152296521089 equals ubuntu's b18564299 values at 4 decimals, so ubuntu's host is valid for this measurement. Caveat: CI prints only the failing pillars.
  - The held-pursuit P1 moves these keys again (q44: urban42_1000t SOCIAL 43.0 to 26.4), so measure after it merges.
- Known limit (testing-planner, min_events review): a key with a live no-data at_the_line cell computes overall over one pillar fewer than its anchor, and no_data_sets_equal calls the two equal. No gate reads it today; if a gate starts to, it needs a fix first.
- Trace of the five #1139 cells (TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE, q58, rpg-planner ruling 2026-12-15): urban s123 500t COMBAT and PROGRESSION: RE-ANCHOR with the recording-rule label "moved by #1139 release of held pursuits; one realization traced". crowded s123 200t COMBAT: RE-ANCHOR, label "intended effect: locked pairs now fight". urban s42 1000t SURVIVAL (no-data at off0, below min_events): HOLD, a no-data cell cannot be pinned. urban s42 1000t ECONOMY: HOLD for now: the value comes from a 10-of-30 population (two bandits, 14 and 16, were frozen all run before #1139 and now kill 16 of the 20 deaths, both heroes included); a HOLD-to-re-anchor goes to the owner at the re-anchor's commit.
- CELL 3 RULED (owner #1093 7753103306, option B, 2026-12-16): urban s42 1000t ECONOMY stays HELD in this re-anchor. It is re-anchored only after TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT lands, with a label citing that ticket. That ticket is scheduled after M1 (owner #1093 7753579941; no pickup before M1 closes, 7609112756), so this re-anchor commits with cell 3 HELD and does not wait for it.
- Baseline tension: the current anchors for these five cells were measured with lock-held bodies (before #1139); the re-anchor pins post-release values.

## Durable state, lifecycle and clocks
N/A: anchor data only.

## Problem
103 SimQ rows are held at stale anchors.

## Approach
One measured re-anchor on current main, using the owner-approved recording rules.

## Revert Path
Revert the anchor commit; the previous anchors return.

## Implementation Notes
Measured on BASE c6952a0ca by kit c6b0ccf36 (sealed root /data/vboxuser/reanchor-held-rows-2, kept until the PR merges): 81 keys x offsets k0..k8, 729 cells, 0 VOID. Anchors written from the sealed rows with the repo's own simq_reanchor / simq_combined_reanchor functions and dump_fixture (scripts /data/vboxuser/reanchor-build.py, reanchor-finish.py, reanchor-fix.py); provenance in provenance.tsv beside this ticket's stored artifacts. Rulings: u24 #634 7767364373, 7767374365, 7767030006, 7773776766, READY 7774297594; owner #1093 7767124030, 7766972635, 7773246886 (urban_political_seed123_500t PROGRESSION pinned at k0), 7773801693 (Q3, Q4), 7774351085.
Written: 1a 7, 1b 8, 1c 3, 1d 1, Q1 guards 7, at_the_line 6 (13 cells in at_the_line_cells.json), 5 COGNITION rows retired to no-data, 4 -> 3 straddle rows held, 2 HOLD-fixed unchanged, 74 no-data rows lifted.

## Test Summary
- The 6 slow guards pass on the new anchors (5 corpus guards + selfmodel_probe); kit and reanchor tool tests pass (72).
- Data-only k0 check (the band test's own _pillar_failures, sealed k0 vs fixture, 81 keys): 0 failures introduced by this change, 29 fixed (base 174 -> 145). Tables: k0_vs_fixture_data_only.tsv, k0_base_vs_now_three_sets.tsv.
- Inside scope (116 held rows + 7 Q1 guards) only cell 3's two rows (urban_political_seed42_1000t ECONOMY and SURVIVAL) are red.
- The 143 out-of-scope pre-existing reds are classified in TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS (u24 lane B); they do not gate M1.
- Known gap: urban_political_seed42_1000t ECONOMY is red until the town-defence ticket (TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT) lands: k0 0.3374 vs anchor 0.4299, gap 0.0925 > tolerance 0.086 (owner #1093 7753103306, option B).
- Known gap: urban_political_seed42_1000t SURVIVAL is red until the same ticket lands: anchor B 0.0125, k0 no-data.

## Files Changed
tests/simulation_quality/fixtures/grade_anchors.json, tests/simulation_quality/fixtures/at_the_line_cells.json, tests/unit/tools/test_simq_combined_reanchor.py, kit tools/rpg_measure/held_rows_reanchor/, stored artifacts provenance.tsv, k0_vs_fixture_data_only.tsv, k0_base_vs_now_three_sets.tsv.

## Completion Summary
One re-anchor committed: 31+ anchors moved by the combined method, 13 at_the_line cells, 0 failures introduced, 29 fixed; two cell-3 rows stay red and dated (Known gaps above).
