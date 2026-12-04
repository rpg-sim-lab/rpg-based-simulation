---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-THE-CORPUS-REDS-THE-CARAVAN-ROAD-FIX-MOVES-GET-SCOPED-KNOWN-ENTRIES
phase: done
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-THE-CORPUS-REDS-THE-CARAVAN-ROAD-FIX-MOVES-GET-SCOPED-KNOWN-ENTRIES

## Title
The corpus grade reds that the caravan road fix moves get owner-approved scoped known entries

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Request Summary
Owner answer #1045 7417469589, item 3: the caravan road fix (bandit_road hazard 0) moves four corpus scores out of tolerance. They become known reds, `kind: broken`, expiring 2026-12-31, owned by TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED (filed by rpg-planner; it rides with lane B's caravan PR). Testing adds the entries.

Values are from lane B's executed reads (S9 #1045 7416705302; main 2dcceb49d vs branch 71885a45f). Each is shown as main → branch, against the anchor:
- urban_political s42 200t SOCIAL: 38.975 (in) → 29.285 (out), anchor 37.305;
- frontier_living_world s123 200t COMBAT: 0.2589 → 0.2866, anchor 0.2308;
- frontier_living_world s123 200t NARRATIVE: 2.051 → 2.250, anchor 1.865;
- urban_political s123 1000t ECONOMY: 0.4778 (in) → 0.3600 (out), anchor 0.4966.

The pin check the answer asks for: `test_real_file_has_no_owner_for_a_corpus_anchor_after_the_baseline_v1_reanchor` lists frontier_marches s42 200t narrative, frontier_extended s42 200t narrative, unit_selfmodel_pilot s42 1000t, and simq_routing_test s42 1000t. urban_political s42 1000t social was exempted by #1045 7411265419. None of the three tests here is on it, so no exemption is needed.

## Scope
1. Append two entries to `tools/test_architecture/slow_known_reds.yaml`, both `kind: broken`, `owner: rpg-planner`, `ticket: TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED`, `expires_on: "2026-12-31"`, with a note citing 7417469589 item 3, the values and the S9 id:
   - `tests.unit.worldassembly.test_corpus_diversity::test_urban_political_seed42_200t_social_grade_stability`;
   - `tests.unit.worldassembly.test_corpus_diversity::test_frontier_living_world_seed123_200t_combat_narrative_grade_stability`.
2. urban_political s123 1000t social_economy already has an entry: the EXIT-CODE-2 `flaky` entry, expiring 2026-12-15. A test id resolves to its first matching entry, and the lint rejects a shadowed duplicate, so this ticket does not add a second entry and does not edit the existing one. The ECONOMY move and its owning ticket go into the coming owner ask that corrects the four EXIT-CODE-2 entries.

## Out of Scope
- Editing any existing entry, including urban_political s123 1000t.
- Any test edit. None of these tests is on the 11-23 pin.

## Acceptance Criteria
- [x] AC1: the two entries are appended with the fields above, and nothing else in the file changes.
- [x] AC2: `tests/unit/tools/test_slow_regression_report.py` passes at `-n 1`, on rpg-planner's host slot.
- [ ] AC3 (at PR time; landing order is testing-planner's): the PR lands with or just before lane B's caravan PR, and its body cites #1045 7417469589 item 3.

## Related Tickets
- TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED (owns the reds)
- TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION (the change)
- TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (holds the existing urban_political s123 1000t entry)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/slow_known_reds.yaml`

## Assumptions / Open Questions
- Until the caravan PR merges, the two entries are stale mappings. That is expected.

## Durable state, lifecycle and clocks
Both entries expire on 2026-12-31. Past that date the reds read EXPIRED, which forces the re-measure decision.

## Problem
Owner-accepted reds from the caravan road fix would otherwise read UNOWNED in the slow lane.

## Approach
Two scoped entries owned by the re-measure ticket. The third test is already owned, and its cause is added in the EXIT-CODE-2 correction.

## Revert Path
Delete the two entries.

## Implementation Notes
- Read owner answer #1045 7417469589 (item 3, "All three as recommended") before the change.
- Appended two entries at the end of `slow_known_reds.yaml`, both `kind: broken`, owner rpg-planner, ticket TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED, added 2026-12-04, expires 2026-12-31, notes citing 7417469589 item 3, the main/branch/anchor values and S9 #1045 7416705302. No catch-all exists, so nothing shadows them; neither test id has an earlier entry. The existing urban_political s123 1000t entry is untouched (Scope 2).
- The 11-23 re-anchor pin (`test_real_file_has_no_owner_for_a_corpus_anchor_after_the_baseline_v1_reanchor`) lists neither anchor (checked on the branch: frontier_marches s42 200t narrative, frontier_extended s42 200t narrative, unit_selfmodel_pilot s42 1000t, simq_routing s42 1000t), so no exemption is needed.

## Test Summary
- 2026-12-04, on rpg-planner's HOST FREE, `-n 1`: `pytest tests/unit/tools/test_slow_regression_report.py -n 1 -q` -> 70 passed in 1.82 s, rc 0. The real-file lint (`test_the_real_known_reds_file_is_loadable_and_lints_clean`) passes with both entries, and the re-anchor pin passes (neither anchor is on it). `git diff origin/main -- tools/test_architecture/slow_known_reds.yaml` is the two appended entries only (AC1).

## Files Changed
- tools/test_architecture/slow_known_reds.yaml (two appended entries, +14)

## Completion Summary
The two corpus guards the caravan road fix moves (urban_political s42 200t SOCIAL; frontier_living_world s123 200t COMBAT and NARRATIVE) are owned `kind: broken` by rpg-planner under TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED until 2026-12-31 (owner #1045 7417469589 item 3). urban_political s123 1000t keeps its existing entry. 70 passed at `-n 1`. AC3 is the PR's landing and citation.
