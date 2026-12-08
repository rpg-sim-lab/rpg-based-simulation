---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-UNIT-SELFMODEL-PILOT-SEED42-1000T-GRADE-UNOWNED
phase: done
date: 2026-12-02
tags: [regression]
---

# TCK-20261202-SLOW-UNIT-SELFMODEL-PILOT-SEED42-1000T-GRADE-UNOWNED

## Title
unit_selfmodel_pilot seed42 1000t COGNITION/ECONOMY/NARRATIVE grade-stability test fails on main and has no owner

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

- Test: `tests.unit.worldassembly.test_corpus_diversity::test_unit_selfmodel_pilot_seed42_1000t_cognition_economy_narrative_grade_stability`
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
- Owner 2026-12-05 (#1045 7436251301 item 5): a known entry owned under TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, whose own 12-13 expiry is re-dated to the same post-milestone date (testing-planner edits slow_known_reds.yaml).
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

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Red in 12 of 12 runs. On 12-04 the failing pillar is ECONOMY (mean 0.3086 against anchor 0.4080), a score drift and not a gained-data case. Disposition: SimQ drift is deferred in M1, so rpg-planner decides between a known-reds entry (rpg's ruling) and an rpg cause. No testing action.

Owner ruling 2026-12-05 (folded in by testing-planner; #1045 7436251301, 7436468808, 7436473131, verified by API; ticket text only, no code or entry changed here). 7436251301 item 5: kept as a known entry under TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, whose 12-13 expiry moves to 2026-12-31 (7436468808 item 3). 7436468808 item 1: the pin `..._has_no_owner_for_a_corpus_anchor_after_the_baseline_v1_reanchor` exempts `unit_selfmodel_pilot_seed42_1000t_cognition_economy_narrative`, with a comment citing both comments in the UP42 form. This ticket closes when that entry lands.

## Test Summary
Nothing was run. The failing values are from the Slow regression check-run annotations of run 47387037946 (schedule, 9a6e2e5d3, 2026-12-04).

## Files Changed
None in this ticket. The known entry landed in #1067 (93751879e): tools/test_architecture/slow_known_reds.yaml.

## Completion Summary
Closed 2026-12-05 by testing-planner with no code change. This ticket asked for an owner for an unowned slow red. Owner answer #1045 7436251301 gave the route, and #1067 (93751879e) landed the scoped known entry: kind broken, owner rpg-planner, ticket TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, expiring 2026-12-31. The red is now owned, so this ticket's ask is met. Run 47387037946: `unit_selfmodel_pilot_seed42_1000t -- 1 pillar(s) drifted beyond evidence-derived score tolerance: ECONOMY: mean_score=0.3086 across 1 trials outside tolerance of anchor_score=0.4079822616407982 (abs_floor=0.05)`. The pin exemption for this row also landed in #1067. The cause stays with TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT; this close does not fix or re-anchor anything. If the entry expires on 2026-12-31 without a fix, the red shows as EXPIRED, and that is the owning ticket's to handle, not a reopen of this one.
