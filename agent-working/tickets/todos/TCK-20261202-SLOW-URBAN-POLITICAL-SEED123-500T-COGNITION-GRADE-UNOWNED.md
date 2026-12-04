---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-URBAN-POLITICAL-SEED123-500T-COGNITION-GRADE-UNOWNED
phase: open
date: 2026-12-02
tags: [regression]
---

# TCK-20261202-SLOW-URBAN-POLITICAL-SEED123-500T-COGNITION-GRADE-UNOWNED

## Title
urban_political seed123 500t COGNITION grade-stability test fails on main and has no owner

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

- Test: `tests.unit.worldassembly.test_corpus_diversity::test_urban_political_seed123_500t_cognition_grade_stability`
- first failing run 46413614952 at 6d7b8f93c (2026-11-30, workflow_dispatch); last tested run before it 46314823206 at 318a5e311, where this test was not failing. Commits between (first parent): #1027, #1024 (PERC-02b), #1028, #1029, #1030, #1031 (a newborn flees), #1032 (mid-run spawn placement tests walkability and bounds), #1033, #1034, #1035.
- Still failing at 86cf9178 (scheduled run 46579968287, #390). Logs are 403 from this host, so the failing value is not read here.
- These corpus grade-stability tests come and go between runs (#390: NEW and FIXED lists, 11-24 to 11-30), and four others in the family fail and pass on the same sha (the slow_known_reds notes). So a single first-failing run doesn't establish a cause. TCK-20261024 (#792) fixed this test's None-average crash; it fails again, cause not read.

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

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Red in 7 of the last 7 runs (from 46413614952) and passed in the 5 before. Same "COGNITION: pillar gained data (anchor is no-data, live='A')" class as the two simq_routing tickets, but its window is different (11-30: #1024 to #1035, not #996). Disposition: include it in the same rpg ruling, with its own window.

## Test Summary

## Files Changed

## Completion Summary
