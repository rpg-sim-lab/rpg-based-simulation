---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN
phase: inprogress
date: 2026-12-08
tags: [testing]
---

# TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN

## Title
The event-extractor characterization tests and one agent_orchestration test fail only in a long `-n 1` process and pass alone; find the cause

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P1

## Request Summary
Found by the route test-scope selector check (S9 #1045 7506624331 + 7506631968, head 029c93423, 2026-12-08). One `-n 1` process ran 447 files (/mnt/data2/rpg-measure/route-test-scope-selector/tests_029c93423.out). The branch changes no src. Two failures from that run:
1. `tests/unit/observability/test_event_extractor_characterization.py`: 6 failed, "140/1400 pinned outputs moved ... mode LIGHT -> NORMAL".
2. `tests/agent_orchestration`: 1 collection error, `ModuleNotFoundError: No module named 'agent_orchestration'`.

Classify run (S9 #1045 7518204695, head 3c3b5f23a, outputs classify_*.out in the same folder): the extractor file alone passes in the repo .venv ("12 passed in 52.96s") and in /mnt/data/venv-sync2 ("12 passed in 51.39s"). tests/agent_orchestration alone passes ("59 passed in 2.63s"). So it is not the env. The lead asked for this ticket (#1045, after 7518299625).

rpg-planner's case: lane A's S2a sweep had the same extractor file red (lifecycle_full_coverage_world, 531 moved), first charged to S2a. Lane A's next S2a sweep runs that file alone as its own step to split the order part from any real S2a part (lane A's diag shows entity 5 stepping the other way at tick 20 under S2a, so part may be real).

Caution, as in TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN: the observed fact is order dependence only. Do not call it a state leak until a bisect shows one. "mode LIGHT -> NORMAL" suggests some mode or config read at import or as a global, but that is unproven.

## Scope
1. Reproduce each failure from the 447-file order in one `-n 1` process, on a host-free slot under its own S9.
2. Bisect the preceding files to the smallest prefix that makes each fail.
3. Fix the real cause: a fixture reset if a test leaks state, the code if module or global state survives where it should not, or the collection setup for (2) (package name or rootdir/sys.path). Never change the pinned outputs or weaken an assertion.

## Out of Scope
- Re-pinning the characterization outputs (owner ask).
- S2a's own effect on the extractor outputs (rpg-planner, lane A).
- The selector fix (TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE), which now runs one command per CI lane group to avoid this.

## Acceptance Criteria
- [ ] AC1: the cause of each failure is named here, with the bisect evidence (smallest failing prefix, or proof it is timing/wall-clock).
- [ ] AC2: the 447-file order passes both, and each passes alone.
- [ ] AC3: a regression guard exists if the cause is shared state.

## Related Tickets
- TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN (same family; its test_live_anomaly_worker was also red in the S2a archive check on 12-08)
- TCK-20261130-TWO-NAVIGATION-TRACKING-TESTS-FAIL-ONLY-AFTER-THE-ENGINE-AND-ARCHITECTURE-CHUNK (same family)
- TCK-20261023-FOUR-TESTS-FAIL-ONLY-IN-A-WIDE-SCOPED-RUN-ORDER-DEPENDENT (earlier mis-framing as a leak)
- TCK-20261028-EVENT-EXTRACTOR-CHARACTERIZATION-TESTS (where the pins come from)
- TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE (where it was found)

## Related Docs
- docs/plans/test_architecture/roadmap.md §4.5 (failure triage)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/route-test-scope-selector/ (tests_029c93423.out, test_list_029c93423.txt, classify_*.out; on the owner's delete list once this ticket closes)

## Related Code Areas
- tests/unit/observability/test_event_extractor_characterization.py
- tests/agent_orchestration/
- src/observability/ (event extractor mode)

## Assumptions / Open Questions
- Pair it with the other two same-process tickets for one investigation slot.

## Durable state, lifecycle and clocks
None.

## Problem
Two test files pass alone but fail late in one long process. That makes local route runs and lane sweeps report false reds.

## Approach
Reproduce from the recorded order, bisect, fix the cause, add a guard.

## Revert Path
Revert the fixture or code fix. The tests go back to order-dependent.

## Implementation Notes
2026-12-09 (testing-planner): priority raised from P2 to P1. This is point 4 of the owner's test-trust direction (#1045 7539452891): a golden test that is red only because of run order teaches agents to ignore reds. It is the next testing dispatch after the selector PR and the AC5 re-anchor, and it shares one investigation slot with TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN.

2026-12-10 (testing-planner, relaying agent-working-planner-u24): patch B (tests/agent_orchestration imports; sha256 8dc9529ebf183ae4de081b7e90bb41310b0da6bd64ebaf6949b656ba716175f1) is approved as written, option (1). Amended acceptance, verbatim: "no sys.path insert of tools/ in tests/agent_orchestration; the tools/agent-monitoring insert in test_bootstrap_vocabulary_equality.py stays". Proof under its own S9: each of the 5 files alone, then the directory (59 passed); result lines go to agent-working-planner-u24. Approvals recorded at #1045 7580519255 (agent-working-planner-u24 OK on 8dc9529e with this amended acceptance; rpg-planner OK on 3e08cd48). Patch A (tools/entity_lifecycle_score.py, child ticket TCK-20261210-THE-LIFECYCLE-SCORE-RUN-HELPER-RESTORES-THE-OBSERVABILITY-MODE-IT-SETS, sha256 3e08cd485592b2dc3b13fd942c01ae7c4f7c5461b2f62c67b3295e0b2528444b) waits for rpg-planner. One commit per patch, and one proof script covering both.

Run history before the 2026-12-10 owner rules (#1045 7580614369: runs, pushes, CI fixes and deletes are the domain planner's call, noted here; no more S9/S10/S12 records on #1045), kept as history:
- Stage 1 probes: S9 #1045 7580116693 item b, script run_stage1_probe.sh e02a66d1 (v1 d8b34b9e), rpg GO 15:37, head caea7c340; result posted #1045 7580279821; S12 of its 3 ids #1045 7580289519.
- Stage 1b: S9 #1045 7580329147, script run_stage1b_name.sh f25a0f86 (v1 1add3ef6), rpg GO 15:43; analysis #1045 7580407462; S12 of its 8 ids #1045 7580420506.
- Approvals of the two patches: #1045 7580519255 (rpg-planner on A 3e08cd48; agent-working-planner-u24 on B 8dc9529e).
From now on each run is recorded in these notes with: script sha, head, rpg GO time, result.

## Test Summary

## Files Changed

## Completion Summary
