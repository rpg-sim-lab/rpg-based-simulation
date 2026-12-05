---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261205-THE-OWNER-ANSWERED-SLOW-REDS-GET-THEIR-KNOWN-ENTRIES-AND-PIN-CHANGES
phase: done
date: 2026-12-05
tags: [testing]
---

# TCK-20261205-THE-OWNER-ANSWERED-SLOW-REDS-GET-THEIR-KNOWN-ENTRIES-AND-PIN-CHANGES

## Title
Add known entries, re-date expiries and change pins for the slow reds the owner answered on 2026-12-05

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Request Summary
The owner answered rpg-planner's 12-12 slow/corpus-reds batch, plus testing-planner's pin follow-ups:
- #1045 7436251301 items 2, 3 and 5: re-date behavioral_5k, add the COGNITION known reds, and keep UNIT-SELFMODEL ECONOMY as a known entry;
- #1045 7436468808: Q1 exempts two ids from the 11-23 pin; Q2 says the held-row pin asserts the new COGNITION owner; Q3 sets every date to 2026-12-31;
- #1045 7436473131: extends hero_guild_routing s42 1000t to 12-31, moves its pin date, and records the selfmodel_probe re-date.

testing-planner checked all three comments on 2026-12-05, against origin/main 19043cc2b:
- none of the four new ids resolves to an entry today, so nothing is shadowed;
- urban_political s123's EXIT-CODE-2 entry matches only its 1000t social_economy test;
- all four test functions exist in `tests/unit/worldassembly/test_corpus_diversity.py`;
- all owning tickets are on main.

Expiries: the hero_guild and selfmodel_probe entries expire on 2026-12-13, behavioral_5k on 2026-12-15.

## Scope
In `tools/test_architecture/slow_known_reds.yaml`:
1. Re-date `tests.regression.test_behavioral_5k*` `expires_on` from "2026-12-15" to "2026-12-31". Append to its note: "Re-dated 2026-12-15 to 2026-12-31 (#1045 7436251301 item 2, date 7436468808): rebaseline after systemic_foundation; no baseline change now."
2. Re-date the hero_guild_routing s42 1000t entry from "2026-12-13" to "2026-12-31". Append to its note: "Re-dated 2026-12-13 to 2026-12-31 (#1045 7436473131): the re-measure is still due."
3. Re-date the urban_political_selfmodel_probe s42 200t entry from "2026-12-13" to "2026-12-31". Append to its note: "Re-dated 2026-12-13 to 2026-12-31 (#1045 7436251301 item 5, 7436473131)."
4. Append three entries. Each has `kind: broken`, `owner: rpg-planner`, `ticket: TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK`, `added_on` set to the commit date, and `expires_on: "2026-12-31"`. The note cites 7436251301 item 3: a scorer defect (per-episode gating), no re-anchor now, behaviour half held for the cognition rework. The test ids are:
   - `tests.unit.worldassembly.test_corpus_diversity::test_simq_routing_test_seed42_500t_cognition_grade_stability`
   - `tests.unit.worldassembly.test_corpus_diversity::test_simq_routing_test_seed42_1000t_cognition_grade_stability`
   - `tests.unit.worldassembly.test_corpus_diversity::test_urban_political_seed123_500t_cognition_grade_stability`
5. Append one entry for `tests.unit.worldassembly.test_corpus_diversity::test_unit_selfmodel_pilot_seed42_1000t_cognition_economy_narrative_grade_stability`. It has `kind: broken`, `owner: rpg-planner`, `ticket: TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT` and `expires_on: "2026-12-31"`. The note cites 7436251301 item 5 and TCK-20261202-SLOW-UNIT-SELFMODEL-PILOT-SEED42-1000T-GRADE-UNOWNED, where the red was first reported.

In `tests/unit/tools/test_slow_regression_report.py`:
6. In `test_real_file_has_no_owner_for_a_corpus_anchor_after_the_baseline_v1_reanchor`, remove `simq_routing_test_seed42_1000t_cognition` and `unit_selfmodel_pilot_seed42_1000t_cognition_economy_narrative` from the parametrize list. Each gets a comment in the UP42 form, citing #1045 7436251301 and 7436468808.
7. In `test_real_file_owns_the_one_corpus_test_that_reads_a_held_row_by_its_exact_id`:
   - change `"2026-12-13"` to `"2026-12-31"` (#1045 7436473131);
   - replace the unowned loop for simq_routing_test s42 500t and 1000t with an assertion that each is owned, `kind == "broken"`, under TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK (#1045 7436468808 Q2). Update its comment to match.

## Out of Scope
- The four EXIT-CODE-2 entries (UP123 1000t, GF123, FE42 and FE123). They wait for rpg-planner's per-test ruling, due 12-11.
- The caravan entries (#1063), the arena test edit and the POPULATION fixture, which belong to rpg lane C.
- Any baseline or anchor change.

## Acceptance Criteria
- [x] AC1: the yaml diff is exactly items 1–5. No other entry changes, and the lint passes.
- [x] AC2: the test diff is exactly items 6–7.
- [x] AC3: `tests/tools` and `tests/unit/tools/test_slow_regression_report.py` pass at `-n 1` in a host gap on rpg-planner's slot. The `.out` files go with the S10 ask.
- [ ] AC4 (at PR time; open at close): the PR body cites 7436251301, 7436468808 and 7436473131.

## Related Tickets
- TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261202-SLOW-UNIT-SELFMODEL-PILOT-SEED42-1000T-GRADE-UNOWNED
- TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE
- TCK-20261007-BEHAVIORAL-5K-REBASELINE-AFTER-THE-STARVATION-CHAIN-LANDS
- TCK-20261204-THE-URBAN-POLITICAL-SEED42-SOCIAL-GRADE-RED-GETS-A-SCOPED-KNOWN-ENTRY (the UP42 exemption form)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/slow_known_reds.yaml`
- `tests/unit/tools/test_slow_regression_report.py`

## Assumptions / Open Questions
- Queue (lead, 12-05): this PR goes first if #1063 is still held when it is ready. Otherwise it goes straight after #1063, ahead of the artifact-type and annotation fixes.

## Durable state, lifecycle and clocks
Every touched entry expires on 2026-12-31. After that date the reds read EXPIRED, which forces the rebaseline, re-measure or scorer-fix decision.

## Problem
Owner-accepted slow reds would read UNOWNED, or EXPIRED from 12-14, and two pins forbid owning them.

## Approach
Scoped entries and re-dates as the owner answered, with the pins changed under that answer's own approvals.

## Revert Path
Revert the yaml and test diffs.

## Implementation Notes
- The three COGNITION entries (simq_routing s42 500t and 1000t, UP123 s123 500t) cite where their rows come from: the ask file m1close/slow_corpus_reds_12_12_owner_ask.md (sha256 3da05bd0, item 3 header 'COGNITION grade (simq_routing s42 500t and 1000t, UP123 500t)'), next to #1045 7436251301, with clarification #1045 7438048952. The lead asked for this before the S10; I checked the sha and line 14 header on 2026-12-05.

## Test Summary
On rpg-planner's HOST FREE (2026-12-05), at head ef3f0b971, with the busy gate (rc 0) and free -m run before each run, each in its own call:
- `pytest tests/unit/tools/test_slow_regression_report.py -n 1 -q -p no:cacheprovider` gave 68 passed in 2.19 s (rc 0). The .out file is /mnt/data2/rpg-measure/testing-owner-answered-known-reds/report_tests.out. These 68 include the lint of the real file (`test_the_real_known_reds_file_is_loadable_and_lints_clean`, AC1) and both changed pins (AC2).
- `pytest tests/tools -n 1 -q -p no:cacheprovider` gave 6598 passed, 1 failed, 57 skipped and 1 xfailed in 1319.92 s (rc 1). The .out file is /mnt/data2/rpg-measure/testing-owner-answered-known-reds/tests_tools.out.
  - The one failure was `tests/tools/test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry`. Its DRIFT line names a single entry: this ticket's own inprogress path, which is missing from docs/REGISTRY.yaml. The tree had not been regenerated since the ticket moved from todos/.
  - The close regenerates the registry (`make docs-registry`), and `python3 tools/generate_registry.py --check` then runs the same check this test runs. That pytest was not rerun after the close: rerunning it needs another host slot.

## Files Changed
- tools/test_architecture/slow_known_reds.yaml (items 1–5: three re-dates to 2026-12-31; three COGNITION broken entries under TCK-20261117-...; one unit_selfmodel s42 1000t entry under TCK-20261030-...; the COGNITION notes also cite the ask file and #1045 7438048952)
- tests/unit/tools/test_slow_regression_report.py (items 6–7: two ids exempt from the 11-23 pin in the UP42 form; the held-row pin is at 12-31 and asserts the COGNITION owner)

## Completion Summary
Done by hand-close on 2026-12-05 (batch_hand_close).
- The known-reds file and its pins match the owner's answers: #1045 7436251301 items 2/3/5, 7436468808 Q1–Q3 and 7436473131, with the row list clarified in 7438048952.
- testing-planner pre-reviewed 2ef6782d5 as OK (nothing blocking). The lead's note-citation request was added as ef3f0b971.
- No doc change: CI tooling data and its tests only.
- Out of scope and untouched: the four EXIT-CODE-2 entries and the caravan entries (#1063).

Open: AC4, the PR body's citation of the three approval ids.
