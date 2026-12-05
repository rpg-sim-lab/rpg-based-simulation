---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE
phase: open
date: 2026-12-02
tags: [regression]
---

# TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE

## Title
The population-pressure births test fails on main, and the spawn placement change is a candidate by reading

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-12-02, report-only, under the owner's answer on the slow-suite reds (#715 7307994271: "rpg-planner triages, after #1044"; context 7307622443). One ticket per UNOWNED slow red; cause unknown. The slow suite stays non-blocking.

- Test: `tests.integration.scenarios.test_demographics::test_population_pressure_region_responds_to_real_births`
- first failing run 46413614952 at 6d7b8f93c (2026-11-30, workflow_dispatch); last tested run before it 46314823206 at 318a5e311, where this test was not failing. Commits between (first parent): #1027, #1024 (PERC-02b), #1028, #1029, #1030, #1031 (a newborn flees), #1032 (mid-run spawn placement tests walkability and bounds), #1033, #1034, #1035.
- Still failing at 86cf9178 (scheduled run 46579968287, #390). Logs are 403 from this host, so the failing value is not read here.
- Births check (owner terms): the births work (#1019, merged 2026-11-28) landed before the last run where this test passed, 318a5e311, so it is not the first mover. The test builds a 1x1 region (bounds (0,0,1,1)). #1032 changed the mid-run spawn search to refuse a tile outside the world or one that is blocked. A newborn in a 1x1 region may now find no tile. This is by reading, NOT EXECUTED, and the other PRs in the range are not excluded. The death work (#1037, #1042) merged after the first failure, so it isn't the first mover either.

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

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Red in 7 of the last 7 runs (from 46413614952) and passed in the 5 before, matching the filed window. On 12-04 it reads "the births system must actually produce a birth ... assert 0 == 1". Disposition: rpg (cause), with no testing action.

Owner ruling 2026-12-05 (folded in by testing-planner; #1045 7436251301, 7436468808, 7436473131, verified by API; ticket text only, no code or entry changed here). 7436251301 item 4: widen the 1x1 fixture so a free tile exists, and leave `== 1` unchanged. It is a stale fixture after #1032's placement law, not an rpg cause. The fixture edit still needs its own dispatch and the owner's yes for the push.

## Test Summary

## Files Changed

## Completion Summary
