---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS

## Title
A SimQ pillar stops flipping between a score and no score on two versus three events (rethink the min_events=3 no-data line)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 4; src 0-60; layers 1

## Request Summary
Owner ruling #1093 7690021739 (2026-12-14): file now, work it only after the combat-disappearance ticket and the FACTION dead-rules fix land.
The FACTION trace (lane A; /mnt/data2/rpg-measure/faction-trace/held_trace.out 5f28dc01, script 6d5cca7c) found that all 24 held score/no-score flips after #1123 are a pillar's record count crossing min_events=3 (src/simulation_quality quality_report.py:141). Several cells score in only some of 9 offsets (FACTION urban_political s42_1000t 3/9, COMBAT sandbox_world + unit_faction_tension s42_1000t 3/9, COGNITION urban s42_1000t 6/9 and s123_1000t 2/9, generated s42_1000t 2/9), so whatever anchor is chosen flips between runs.

- Owner ruling #1093 7691408432 (amends 7690021739): all 103 held SimQ rows (81 FACTION + 22 score/no-score flips) stay at their committed anchors until this ticket AND TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS land; then ONE re-anchor of those keys. This ticket's result must say how the held cells are to be scored in that re-anchor.

## Scope
1. Measure how often each pillar sits at 1-4 records across the 81 anchor keys (kept outputs first).
2. Propose a no-data rule that does not flip on one event: for example, a lower-confidence grade for few records, a per-pillar minimum, or pooling offsets. Owner picks among options with their effect on the gate.
3. Implement the chosen rule with tests at the boundary, then re-anchor the affected keys once.

## Out of Scope
- The combat-disappearance and FACTION dead-rules tickets, which come first.
- Re-scoring pillars for any other reason.

## Acceptance Criteria
- A measured table of pillar record counts near the line.
- An owner ruling on the new rule (via the lead), cited.
- Boundary tests (2, 3 and 4 records); the PR names its SimQ coverage. The re-anchor of the affected keys moves to TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS (rpg-planner, 2026-12-14); this ticket delivers the at_the_line mechanism that re-anchor uses.

## Related Tickets
- TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE
- TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE
- TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD (#1125)

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- /mnt/data2/rpg-measure/faction-trace/held_trace.out

## Related Code Areas
- src/simulation_quality/

## Assumptions / Open Questions
- The rule choice is a design call for the owner.
- Offsets are fewer real samples than they look (combat-vanishes trace, lane B, analyse_offsets.out a8aa117b): in sandbox_world and unit_faction_tension s42_1000t, end-state hashes differ for every offset, but body movement and combat are identical across offsets up to t600, and identical throughout for groups of offsets (before {1},{2,3,5,6},{4},{7}; after {1},{2,3,4,5,6},{7}). A "scored in N of 9 offsets" count there rests on 3-4 trajectories. Measure distinct trajectories per key in step 1 and weigh them in the rule.

## Durable state, lifecycle and clocks
N/A (a scoring rule over run outputs; nothing persists in the world).

## Problem
One event more or less turns a pillar's grade into "no score", so anchors on low-activity cells are unstable.

## Approach
Measured first (81 keys), then the owner ruled: `min_events` stays 3 and the 11 straddling cells get a typed `at_the_line` anchor status with a report-only list. The one re-anchor is its own ticket.

## Revert Path
Revert the merge commit: the `at_the_line` status and its cell list go away. No anchor fixture changed and `min_events` is 3 before and after.

## Implementation Notes
- Owner ruling #1093 7695079193 (2026-12-14, "Approve"): min_events stays 3; the straddling cells (11 on the step-1 counts) get a typed `at_the_line` anchor status (a live no-data or an in-band score passes), and every compare prints a report-only list of them with their live counts. Takes effect in the one re-anchor after #1131.
- The status and the list live in `tools/test_architecture/simq_{pillar_compare,reanchor,combined_reanchor}.py` (testing-planner's). The change list went to rpg-planner on 2026-12-14. Lane A's part: `test_corpus_diversity` anchor reading, contract section 11.3 with the limit line, and the boundary tests.
- AC3 amended (rpg-planner, 2026-12-14): the re-anchor moved to its own ticket (owner #1093 7691408432, 7695290727, 7695079193). No anchor fixture changes here.
- testing-planner agreed that this lane edits the three `tools/test_architecture/simq_*` modules and reviews them by comment.
- manifest line deferred: it pushes the rpg cards past the 456 cap (#1093 7673971988); lead told. `tools/evaluate_simq.py` is edited here as RPG-domain (rpg-planner ruling, 2026-12-14).
- rpg-planner ruling (2026-12-14): the owner approved the status for the 11 cells of counts.out dd580764, not for any straddling cell. They are listed in `tests/simulation_quality/fixtures/at_the_line_cells.json`; `simq_reanchor --combined` writes at_the_line only for a listed cell, and any other straddling cell takes the earlier rules (held unless in band or ruled). Read from cells.tsv 79bb5f80: COGNITION 3, COMBAT 2, FACTION 6.
- Review findings fixed (2026-12-14): a committed-anchor shape test would have failed on the first at_the_line anchor; a committed at_the_line cell no-data in all nine runs would have been re-anchored to no-data as "in band" (a code path only, no such anchor exists yet); `evaluate_simq`'s at_the_line branch had no test.
- Docs search (2026-12-14): contract section 11.3 is updated here; `docs/mechanics/04_strategic_cognition.md` only records a past `evaluate_simq` A/B trial and does not change. Left for testing-planner: `docs/plans/test_architecture/reference/baseline_change_policy.md` still says an unstable cell is anchored to the pair's value, which the listed `at_the_line` cells now differ from.
- Push approval: rpg-planner approved the push after q19 (owner #1045 7580614369: planners decide pushes). The `data/runs/` entries q19 left were written by the tests and cleaned by id (list sha d4c12d49), accepted under that approval.
- Kit: branch `evidence/min-events-line-kit`, commit ed7214b86 (never merged).
- Limit: the status is set from the offsets measured at one commit; a later src change can push another cell across the line, which then fails as lost or gained data until the next re-anchor.

## Test Summary
Passed on head 5fb075059 (q19): `tests/simulation_quality`, `tests/unit/tools`, `tests/architecture` (not slow/extra_slow), corpus subset, code health, import contracts.
Host runs under rpg-planner's GO, venv-sync2 (kit scripts in /mnt/data2/rpg-measure/min-events/):
- v2 (tests-1214-182202): 1643 passed, 82 skipped (test_simq_*, tests/static, test_report, test_grade_regression, test_evaluate_harness, the evaluate_simq scope test, test_session_*); corpus guard subset 4 passed.
- v3 (tests-1214-182503), after one typing line: 194 passed, 82 skipped; corpus subset 4 passed; mypy on the three tool modules 13 errors on head and the same 13 on origin/main copies, none new (CI does not type-check `tools/`).
- q18 (tests-1214-191104, head cb32a7cd7, kit v3): 202 passed, 82 skipped; corpus subset 4 passed; mypy "new mypy errors: 0" (13 on head, 13 on origin/main copies).
- q19 (tests-1214-213051, head 5fb075059 with origin/main feebbacd7 merged, kit v4 e4151be2): `tests/simulation_quality` 649 passed, 64 skipped; `tests/unit/tools` 1655 passed; `tests/architecture` 273 passed (all not slow/extra_slow); corpus subset 4 passed; `codebase.health check` OK (2 new and 2 worse findings, all report-only duplicate blocks in `src/observability/`, untouched here); import contracts 17 kept, 0 broken; no tree changes. The tests wrote 45 `data/runs/` entries, cleaned by id under S12 (list `data_runs_new.ids`, sha d4c12d49).

## Files Changed
- `tools/test_architecture/simq_pillar_compare.py`, `simq_reanchor.py`, `simq_combined_reanchor.py`
- `tools/evaluate_simq.py`
- `tests/simulation_quality/fixtures/at_the_line_cells.json` (new), `tests/simulation_quality/test_evaluate_harness.py`
- `docs/simulation_quality/quality_scoring_contract.md` (section 11.3)
- `tests/unit/tools/test_simq_{pillar_compare,reanchor,combined_reanchor}.py`, `tests/simulation_quality/test_{grade_regression,report}.py`, `tests/unit/worldassembly/test_corpus_diversity.py`

## Completion Summary
`min_events` stays 3. The 11 cells that straddle it (COGNITION 3, COMBAT 2, FACTION 6) can be anchored `at_the_line`: a live no-data passes, a live score must still be inside its band and score tolerance, and every compare prints a report-only list of them with their live event counts. No anchor fixture changed; the status takes effect in the one re-anchor (TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS), which re-derives the set. The `tools/evaluate_simq.py` manifest line is deferred (#1093 7673971988).

Known gap: the status is set from the offsets measured at one commit; a later src change can push another cell across the line, which then fails as lost or gained data until the next re-anchor.
Known gap: `docs/plans/test_architecture/reference/baseline_change_policy.md` still says an unstable cell takes the pair's value; left to testing-planner.
Known gap: the manifest line for `tools/evaluate_simq.py` is deferred (#1093 7673971988).
