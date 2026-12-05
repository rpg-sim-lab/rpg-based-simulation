---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE
phase: done
date: 2026-12-02
tags: [regression]
---

# TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE

## Title
The population-pressure births test fails on main, and the spawn placement change is a candidate by reading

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
- `agent-working/stored_artifacts/TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE/` (plan, investigation, test_plan; written at close)

## Related Code Areas
- tests/unit/worldassembly/test_corpus_diversity.py, tests/integration/scenarios/test_demographics.py

## Assumptions / Open Questions
- Owner 2026-12-05 (#1045 7436251301 item 4): widen the 1x1 fixture so a free in-world tile exists for the child (#1032's placement law is correct); `assert len(children) == 1` is unchanged. Executed on main 183db2e9c: rc 1 at test_demographics.py:375, 0 children after the pregnancy step passed.
- Whether the test is deterministic on one sha; the family's notes say some are not.

## Durable state, lifecycle and clocks
- None: triage.

## Problem
A slow test fails on main with no owner, so the slow run is red with nobody tracing it.

## Approach
Read the failing value, then decide between a fix, an owner question and a scoped known entry.

## Revert Path
Revert this ticket's test commit: the fixture region goes back to `bounds_=(0, 0, 1, 1)`. No code changes.

## Implementation Notes
Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Red in 7 of the last 7 runs (from 46413614952) and passed in the 5 before, matching the filed window. On 12-04 it reads "the births system must actually produce a birth ... assert 0 == 1". Disposition: rpg (cause), with no testing action.

Cause (executed, lane C kit evidence/cognition-tags-kit, part newborn): on the 1x1 region every in-world tile lies within `_SPAWN_REACH` of the two live parents, so `free_spawn_position` raises `NoFreeSpawnTileError` and the birth is recorded as NEWBORN_UNPLACED (src/world/births.py); #1032's placement law (LAW-POSITION-IN-WORLD) is correct and the fixture was stale. Change: `test_population_pressure_region_responds_to_real_births` builds its region with `bounds_=(0, 0, 2, 2)`, and its docstring states why; `assert len(children) == 1` is unchanged. No src change. Dispatch: rpg-planner, lane C; landed together with TCK-20261204-ARENA-QUEST-PROGRESSION-TEST-READS-33-EVOLUTION-POINTS-AFTER-THE-FIGHT-XP-CHANGE on branch slow-reds-test-edits-1212.

Owner ruling 2026-12-05 (folded in by testing-planner; #1045 7436251301, 7436468808, 7436473131, verified by API; ticket text only, no code or entry changed here). 7436251301 item 4: widen the 1x1 fixture so a free tile exists, and leave `== 1` unchanged. It is a stale fixture after #1032's placement law, not an rpg cause. The fixture edit still needs its own dispatch and the owner's yes for the push.

## Test Summary
Executed 2026-12-05 on head af7c7b87a (chain /mnt/data2/rpg-measure/test_edits_1212/chain.sh sha256 961a676a, fresh `git archive` tree, frozen venv, `-B`): target run (the 3 arena tests and the population-pressure test, slow and extra_slow included) 4 passed; full run: tests/unit 12247 passed, 1 failed (tests/unit/observability/test_live_anomaly_worker.py::test_worker_lifecycle_in_process, the known local red of TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN); tests/integration 1148 passed, 2 xfailed; tests/mechanic_scenarios 239 passed, 2 xfailed; tests/tools 6598 passed, 1 failed (tests/tools/test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry: the branch had moved both tickets from todos/ to inprogress/ without regenerating docs/REGISTRY.yaml; this close commit regenerates it); the edited tests again 4 passed; mypy 0 new errors (baseline 1332 entries). Outputs: /mnt/data2/rpg-measure/test_edits_1212/combined_target_af7c7b87/ and combined_full_af7c7b87/.

## Files Changed
- `tests/integration/scenarios/test_demographics.py` (fixture region bounds and docstring)
- `agent-working/tickets/done/TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE.md` (moved from todos/)
- `docs/REGISTRY.yaml` (regenerated)
- `agent-working/stored_artifacts/TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE/` plan.md, investigation.md, test_plan.md (written at close)

## Completion Summary
DONE. The population-pressure test's region is widened from 1x1 to 2x2, so a free in-world tile exists for the newborn under #1032's placement law; the test's `== 1` child assertion is unchanged (owner #1045 7436251301 item 4). Green on af7c7b87a; see Test Summary. Gap stated: whether the test is deterministic on one sha was not separately measured; it passed in both runs on af7c7b87a.
