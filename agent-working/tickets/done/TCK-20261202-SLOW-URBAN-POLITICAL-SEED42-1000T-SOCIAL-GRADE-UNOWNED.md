---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED
phase: done
date: 2026-12-02
tags: [regression]
---

# TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED

## Title
urban_political seed42 1000t SOCIAL grade-stability test fails on main and has no owner

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-12-02, report-only, under the owner's answer on the slow-suite reds (#715 7307994271: "rpg-planner triages, after #1044"; context 7307622443). One ticket per UNOWNED slow red; cause unknown. The slow suite stays non-blocking.

- Test: `tests.unit.worldassembly.test_corpus_diversity::test_urban_political_seed42_1000t_social_grade_stability`
- first failing run 45507197194 at 0a4fbfd55 (2026-11-24, workflow_dispatch); last passing tested run before it 45396766966 at 4f2f284cb. Commits between: #1013 (replay digest cheaper, byte-identical), #1014 (replay wall-clock timer), #996 (a subject remembers why a place failed; a crowded place is a wait).
- Still failing at 86cf9178 (scheduled run 46579968287, #390). Logs are 403 from this host, so the failing value is not read here.
- These corpus grade-stability tests come and go between runs (#390: NEW and FIXED lists, 11-24 to 11-30), and four others in the family fail and pass on the same sha (the slow_known_reds notes). So a single first-failing run doesn't establish a cause.

## Scope
1. Read the failing assertion (value vs anchor or expectation) from the run's JUnit, through a seat that can read the artifact, or from one local run under its own S9 and a host slot.
2. Bisect only if the read leaves the first mover open; each run gets its own S9.
3. Then either a fix ticket, or an owner question (a re-anchor or expectation change is an owner ask with a file sha), or a scoped known entry with this ticket as owner, if the owner accepts one.

## Out of Scope
- Changing the test, its anchor or a known entry without the owner.

## Acceptance Criteria
- The failing value is read and recorded, and the test ends in one of the three outcomes in Scope 3.

## Related Tickets
- TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (the obsolete owner of the family's other entries)
- TCK-20261123-FOUR-CORPUS-GRADE-STABILITY-GUARDS-PASS-AND-FAIL-ON-THE-SAME-SHA-GET-FLAKY-ENTRIES (the four same-sha flaky guards of the family, owner ruling #715 7090968271)
- overlap scan: #390 and slow_known_reds.yaml; no entry or open ticket owns this test.

## Related Docs
- docs/testing (slow regression), #390

## Related Stored Artifacts
- Slow runs 46579968287, 46413614952, 45507197194 (GitHub Actions)

## Related Code Areas
- tests/unit/worldassembly/test_corpus_diversity.py, tests/integration/scenarios/test_demographics.py

## Assumptions / Open Questions
- Whether the test is deterministic on one sha; the family's notes say some are not.

## Durable state, lifecycle and clocks
- None: triage.

## Problem
A slow test fails on main with no owner, so the slow run is red with nobody tracing it.

## Approach
Read the failing value, then decide between a fix, an owner question and a scoped known entry.

## Revert Path
No code.

## Implementation Notes

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Red in 11 runs and then PASSED in 47299646558 (12-04, e12635d26). The known entry (#1062, expires 12-31) belongs to this ticket, and the SOCIAL breakdown is under way on ubuntu (GO #1045 7417375906). Disposition: no testing action. The breakdown is the decision point, and the 12-04 pass is reported to it.

- 2026-12-12 (rpg-planner's ruling, forwarded by testing-planner): the known-red entry for `test_urban_political_seed42_1000t_social_grade_stability` is retired in `slow_known_reds.yaml`. It passes from db574c48b; the likely cause is bc84b796b (#1076). It passed every nightly that ran it from db574c48b to 6eea61b4c (12-12); #1091 is not the cause. This ticket stays open.
- 2026-12-13 (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL): the grade anchors of all 81 keys were re-measured on f2c89cdaf. urban_political s42 1000t SOCIAL is in band on its anchor (48.99). Closing this ticket is rpg-planner's call.

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
STALE-PREMISE

## Disposition Rationale
#1344 (commit 0fc9a4713) deleted the grade-stability tests in tests/unit/worldassembly/test_corpus_diversity.py, including test_urban_political_seed42_1000t_social_grade_stability.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED: close, retired
```
