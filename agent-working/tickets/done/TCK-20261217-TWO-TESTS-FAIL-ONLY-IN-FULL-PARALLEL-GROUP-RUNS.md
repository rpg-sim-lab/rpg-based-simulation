---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS
phase: done
date: 2026-12-17
tags: []
---

# TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS

## Title
Two tests fail only in full parallel group runs and pass alone

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 3; src 0-30; layers 1

## Request Summary
Behaviour-PR kits keep listing two reds that fail only in a full `-n 2` group run and pass when rerun alone, on head and base
alike. Each time, a planner has to rule them pre-existing by hand. Filed by rpg-planner 2026-12-17 from lane B's q75 report.
1. `tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py::test_v5_fires_for_an_alive_entity_that_acts_outside_the_world_extent`
   fails with `assert 0 > 0` (line 178). It failed in q72's group run on 6cec8cf6e and in q75's group run on fe6ed0b79. It passed in
   q69's and older group runs. It passes alone on every tree.
2. `tests/unit/engine/test_kernel_run_output_stays_out_of_data_runs.py::test_a_kernel_on_a_mocked_rng_writes_no_run_folder_into_the_real_data_runs`
   finds one extra run folder. It failed in q75's group run and in older full group runs on other trees (places-s3 s9_v3,
   held-pursuit final_v6). It passed in q72's group run. It passes alone. Inferred, not shown: a parallel test writes into the
   real `data/runs` while this test counts it.

## Scope
1. Find what each test shares with a parallel worker (global state, the real data/runs folder, the RNG, module caches) and make
   the test isolated. For example, count only run folders created by this test's own kernel, or use a tmp run root.
2. Reproduce first: a group run that fails, then the same group with the fix passing at least 3 times.

## Out of Scope
- Any change to the V5 gate check or to the kernel's run-output behaviour, unless the cause is shown to be there. If it is, stop
  and ask rpg-planner.

## Acceptance Criteria
Rewritten at close; rpg-planner accepted 2026-12-24. The two earlier criteria (3 consecutive full `-n 2` group runs; each cause shown) were not met as written and are not ticked.
- The extra run folder: cause shown, fixed by #1227; no code change here.
- V5: cause not found and not reproduced; the orders, seeds and commits tried are listed below. The test now prints the gate row when it fails.
- A new V5 red reopens this ticket as a possible determinism fault. It is not to be ruled flaky.

## Related Tickets
- TCK-20261116-A-TEST-KERNEL-DOES-NOT-DEGRADE-BECAUSE-AN-EARLIER-TEST-USED-MEMORY (an earlier test-order dependence).
- TCK-20261019-RPG-GATE-EVERY-VALIDITY-ROW-HAS-A-KERNEL-POSITIVE (origin of the V5 positive).

## Related Docs
- docs/testing/test_taxonomy.md

## Related Stored Artifacts
- q72 and q75 group-run outputs under `/mnt/data2/rpg-measure/held-end/`.

## Related Code Areas
- tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py
- tests/unit/engine/test_kernel_run_output_stays_out_of_data_runs.py
- tests/mechanic_scenarios/test_forage_loop_wild_food.py (edited under TCK-20261130-TWO-NAVIGATION...)

## Assumptions / Open Questions
- Is the V5 failure order-dependent (an earlier test leaves state behind) or a race? Not known.

## Durable state, lifecycle and clocks
None.

## Problem
Two tests fail only in full parallel group runs (tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py:178), so every behaviour-PR kit needs a hand ruling on them.

## Approach
Reproduce in a group run, find the shared state, and isolate each test.

## Revert Path
Revert the test-only commits.

## Implementation Notes
- 2026-12-24T03:15Z: testing-implementer-2 deleted its own scratch tree /mnt/data2/tmp-u24/t2-waits (1.2G, results verified, PR #1266 merged); t2-ac3 was already gone. Allowed by testing-planner.
- 2026-12-24: read-only pass, nothing run. Plan sent to testing-planner.
- 2026-12-24: one host job for both tickets asked as q386 (head db5bb91b8, kit sha256 cc07241f8dbd...), withdrawn unrun and replaced by q389 (kit_v2.sh, sha256 16ab97207a32...: q75 steps use venv-ci-lock). Kit and scratch trees: /mnt/data2/tmp-u24/t2-grouprun (mine; delete after the results are verified).
- 2026-12-24: q389 ran 07:10-07:38Z, kit_v2.sh sha256 16ab97207a328ea471d4c7aec8d664f100eaa19c254f40c8fba9cd8a504e1651, head db5bb91b8. EXECUTED: rc a_old=1 a_new=0 chunk=1 m1=1 b_main=0 b_q75=0.
  - data/runs test: with a foreign folder added at Kernel.shutdown, the pre-#1227 test fails on exactly that folder (`{'run_of_another_worker'} == set()`); the current test passes. Fixed by #1227; no code change needed here.
  - V5: not reproduced. gw0's 186 tests in one process (selected=186, missing=[]) pass on db5bb91b8 and fe6ed0b79. Trace: kernel mode NORMAL all 30 ticks, ledger live. The 6 forced bodies are in entity_updates on only some ticks: main 11-16 of 30 each; fe6ed0b79 only body 4 (14), the other five never. Cause of the group-run red not named.
  - Run folders: 531 written to testing-2/data/runs by the job, removed with done_checker --clean-data-runs (ids in the job's out/data_runs_to_clean.txt).

## Test Summary
V5, EXECUTED, no red in any run:
- q389 (head db5bb91b8, kit_v2.sh sha256 16ab97207a328ea471d4c7aec8d664f100eaa19c254f40c8fba9cd8a504e1651): q75's gw0 order (186 tests, one process, PYTHONHASHSEED=0) on db5bb91b8 and on fe6ed0b79 (the commit of the q75 red run).
- q395 (kit_seeds.sh sha256 21dd97d5c6640d89ecda2cc7fac9f047f5c085c5cb4084bdea9cf1e08f10ab7b, tree db5bb91b8): the V5 test alone under PYTHONHASHSEED 0 to 9, and the gw0 order under seeds 1, 2, 3. All 13 pass with the same 81 acting events tick for tick (totals 11 to 16 of 30 ticks, bodies 1 to 6).
- Not tested: a second parallel worker on the host, and @slow tests in a `-n 2` run. CI runs are of different commits.

CI, INFERRED and not read by name (rpg-planner accepted): the Integration job runs tests/integration with `-m "not slow and not extra_slow"`, the file carries only the integration marker, it has no skip or xfail and no known-red entry or conftest skip was found, and the job did not fail in runs 51494153537, 51496388004, 51499974814, 51510191552, 51532715239, 51538636900. The job uploads no junit; that upload is in TCK-20261224-SLOW-REGRESSION-RUNS-TWICE-A-DAY-AND-THE-RPG-GATE-REPORT-ONLY-BY-HAND.

## Files Changed
- tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py (the first V5 assert shows the row)

## Completion Summary
The data/runs red was another worker's run folder and #1227 already fixed it. The V5 red could not be reproduced; its cause is not known.

