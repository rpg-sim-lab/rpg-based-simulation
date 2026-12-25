---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-LONG-RUN-STABILITY-TESTS-ARE-COLLECTED-BUT-ALWAYS-SKIPPED-IN-CI
phase: open
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-LONG-RUN-STABILITY-TESTS-ARE-COLLECTED-BUT-ALWAYS-SKIPPED-IN-CI

## Title
The long-run stability tests are collected by the slow workflow but always skipped in CI, so nothing checks them

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P3

## Request Summary
Filed by testing-planner (ubuntu) on 2026-12-04, from its share of the testing queue (#1045 7417082241: "the 3 extra_slow files never run in CI"). The JUnit of Slow regression run 47299646558 shows that the slow workflow does collect these four tests but skips each one under `CI == "true"`:
- `tests/integration/world/test_long_run_stability.py::test_long_run_stability`: "Mid-tick throttle fires at wall-clock-dependent moments on CI, producing non-deterministic state across runs". The file was last changed 2026-08-19.
- `tests/certification/test_cert_long_run_stability.py`: `test_long_run_pure_stability` (persistence I/O inflates tick latency), `test_long_run_runtime_stability` (CI runner too slow) and `test_long_run_determinism_parity` (the emergency throttle fires at wall-clock moments).

The other two files in that request do run in CI. `tests/arena/test_arena_quests.py` has a new red, filed as TCK-20261204-ARENA-QUEST-PROGRESSION-TEST-READS-33-EVOLUTION-POINTS-AFTER-THE-FIGHT-XP-CHANGE. `tests/regression/test_behavioral_5k.py` is red in 12 of 12 runs under the known entry of TCK-20261007-BEHAVIORAL-5K-REBASELINE-AFTER-THE-STARVATION-CHAIN-LANDS, which expires 2026-12-15.

## Scope
1. For each of the four tests, decide one of:
   - (a) Run it in CI deterministically by taking wall-clock out. Use the governor that is pinned or under audit, and check it against TCK-20261014-UNAUDITED-RUNS-DEPEND-ON-HOST-SPEED-THROUGH-PHASE-BUDGETS-EVEN-WITH-THE-PINNED-NORMAL-GOVERNOR. Then drop the skip.
   - (b) Keep it local-only, and name the lane and cadence that run it.
   - (c) Retire it, if another test already covers the same law. Candidates are the determinism and replay-digest tests and the certification suite.
2. Before choosing, measure whether each test passes locally on main. That is heavy (2,000 to 5,000 ticks) and needs the ubuntu lead's GO.
3. Carried over from TCK-20261216-THE-LONG-RUN-GRADE-BAND-TESTS-GET-A-CALIBRATION-REPORT-IN-THE-SCHEDULED-SLOW-JOB (merged here, owner #1093 8067514804): `tests/simulation_quality/test_grade_regression.py::test_grade_within_anchor_band_long_run`, whose 18 params always skip in the scheduled slow run ("Calibration report not found"), gets its own recorded choice under item 1. Deleting it is proposed, because the nightly score run covers these long runs, and needs the owner's yes first.

## Out of Scope
- Changing the throttle or the governor (rpg/engine).
- test_behavioral_5k's rebaseline (rpg's ticket).

## Acceptance Criteria
1. Each of the four tests has a recorded choice (a), (b) or (c), with its reason.
2. Under (a) the test runs, unskipped, in a Slow regression run on main. Under (b) the lane is named in the test's docstring. Under (c) the covering test is named.
3. `test_grade_within_anchor_band_long_run` has its own recorded choice; it is deleted only after the owner has said yes.

## Related Tickets
- TCK-20261014-UNAUDITED-RUNS-DEPEND-ON-HOST-SPEED-THROUGH-PHASE-BUDGETS-EVEN-WITH-THE-PINNED-NORMAL-GOVERNOR
- TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT (the same host-speed class)

## Related Docs
- `docs/testing/test_taxonomy.md`
- `docs/engine/performance_contract.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `tests/integration/world/test_long_run_stability.py`
- `tests/certification/test_cert_long_run_stability.py`
- `.github/workflows/slow-regression.yml`

## Assumptions / Open Questions
- Assumed from the skip reasons: the tests may pass locally. That is not measured.

## Durable state, lifecycle and clocks
Clocks: wall-clock throttling is the reason for the skip. Nothing durable.

## Problem
Four collected tests give no signal in CI. Their CI status reads "skipped", not "never run", so the gap is easy to miss.

## Approach
Decide per test (Scope 1) after a measured local run.

## Revert Path
Ticket only. Delete this file.

## Implementation Notes
_(none yet)_

## Test Summary
Nothing was run. The evidence is the JUnit of Slow regression run 47299646558.

## Files Changed
_(none yet)_

## Completion Summary
_(open)_
