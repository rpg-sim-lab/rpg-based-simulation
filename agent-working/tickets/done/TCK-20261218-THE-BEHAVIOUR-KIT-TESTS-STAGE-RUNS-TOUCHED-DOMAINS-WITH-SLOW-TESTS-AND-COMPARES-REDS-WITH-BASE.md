---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE
phase: done
date: 2026-12-18
tags: [testing, architecture]
---

# TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE

## Title
The behaviour kit tests stage runs touched domains with slow tests and compares reds with base

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Ticket 3 of 4 in `docs/plans/test_architecture/standard_behaviour_kit.md` (owner #1093 7836193209; lead approved with notes on 2026-12-18). The hand-written per-PR kit rule ends when tickets 1, 2 and 3 have landed (lead Q4). This ticket covers the owner rule that a behaviour kit runs @slow tests in touched domains and the PR body lists them (#1093 7709730784).

## Scope
1. Selector: changed paths (base..head) map to test targets.
   - Every test dir of each touched domain, @slow included: `-m "not extra_slow"`.
   - Always tests/mechanic_scenarios and tests/architecture.
   - Every test file that names a changed module (a grep over tests for each module's dotted path and file stem).

   The selector is either an `--include-slow` mode of `tools/test_architecture/route_scope.py` (which today excludes slow by design and maps 5 domains) or a kit-local selector that reuses its domain map. The PR states which, and why. The domain map must cover every `src/` top-level package. A package with no mapped test dir is reported, not skipped silently.
2. The tests stage in `behaviour_kit`. It runs after the cells stage, never alongside it (busy_gate counts the kit's own pytest as heavy).
   - Collected-vs-ran check: the sum of outcomes must equal "N items", and INTERNALERROR is grepped. A shortfall is a STOP.
   - The red grep matches status tokens only.
   - Head reds are rerun on base and compared by test id: "pre-existing" when also red on base, a FINDING when red on head only.
   - Basetemps are removed after the `.out` is written.
3. The report lists the @slow tests that ran, in a block ready to paste into the PR body.

## Out of Scope
The cells stage (ticket 2) and SimQ (ticket 4). Changing CI test lanes.

## Acceptance Criteria
- AC1: unit tests for the selector over synthetic changed-path sets, with every top-level package covered (no host slot).
- AC2: unit tests for the collected-vs-ran check and the red comparison on fixtures cut from real q94 section-3 outputs.
- AC3: on #1170's base (02b2c93e7^1) and head (ac3431867), the selector's target list is a superset of q94's hand list (kit r2_kit_v1.sh DOMS plus its grep list) for the same change, or the PR explains each difference. (The ticket first said #1158: a filing slip; testing-planner's ruling 2026-12-20: q94 was the hand kit for food-taboos-r2, #1170.)
- AC4: one host run of the tests stage (rpg-planner's HOST GO), with its report attached.
- AC5: mypy and code health are clean.

## Related Tickets
TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT (ticket 1); TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN (ticket 2).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md.

## Related Stored Artifacts
None tracked. q94 (food-taboos-r2 kit) is on the measurement disk.

## Related Code Areas
tools/test_architecture/route_scope.py; tools/test_architecture/impact_report.py; tools/test_architecture/behaviour_kit/.

## Assumptions / Open Questions
Starts after ticket 1 lands; it can run in parallel with ticket 2. Not on M1's critical path.

## Durable state, lifecycle and clocks
None.

## Problem
Touched-domain @slow selection is written by hand for every kit, and the repo's selector excludes slow tests by design.

## Approach
Add a slow-aware selection and a tests stage with completeness and base-comparison checks.

## Revert Path
Revert the PR. The tests stage goes back to "not yet automated: hand step".

## Implementation Notes
PAUSED 2026-12-20 at the plan stage's reading step (nothing committed, no plan.md yet): testing-planner dispatched the M1 disclosure probe ahead. Read so far: route_scope.py (DOMAIN_TEST_DIRS maps 5 domains; select_tests drops fully-slow files by design), behaviour_kit/stages.py (tests is a NotAutomated entry) and config.py (KNOWN_STAGES). Still to read: q94's section-3 kit (hand list for AC3), runner.py, the Context in static_stage.py.
Scope additions from the dispatch: (a) a kit README under tools/test_architecture/behaviour_kit/ documenting a queue run with the qid snippet (BEHAVIOUR_KIT_HOST_SLOT_ID="queue $qid"); (b) the report heading "Helper shas" says they are read from the kitted head, not the running kit (#1166 7878951579, non-blocking); (c) the tests stage must run alone through the config's stage list (one queue job per stage under seat-comms C3; a stage over 60 min splits by directory root). Lock passing between stages is not built here.
## Test Summary
- AC1, AC2: tests/tools/test_behaviour_kit_tests_stage.py (277 lines) and test_behaviour_kit_run.py; CI green on 2b7198f8f (run 50628050540, every job success; Scenario lane and SARIF skipped as always).
- AC3: selector target list is a superset of q94's hand list; planner ruling 2026-12-20: tests/unit/observability always runs; wolf_starve and the 48 grep names accepted. PR body carries the table.
- AC4: q131 (46:06 wall, peak RSS 1.26 GiB, rc 0, tests stage PASS) exposed a defect: slow_tests.txt was empty (the @slow collect used -v with -q, tree output, parser read 0 of 64). Fixed in 19137761e and 333549194 (the collect is not verbose; a listing that reads fewer ids than pytest selected is a STOP; two CI tests cover it).
- AC4 rerun q144 on 2b7198f8f, change 9b06ac052^1..9b06ac052, roots tests/unit/engine (planner ruling: the defect was in the parser, so 4 ids in 2 files cover it; the full 64-id set cited from q131's collect tree): HOST JOB ENDED rc=0, collected 4 = ran 4 = pytest "4/2122 collected"; 2118 passed + 3 skipped = 2121 = "2121 items"; 0 INTERNALERROR; no listing STOP; wall 8:06, peak RSS 478,528 KB. Folder /mnt/data2/rpg-measure/testing-branch-scope/behaviour-kit-tests-ac3-rerun-engine/.
- AC5: mypy and code health green in CI.

- Non-blocking notes (no code change here):
  1. Count gap, settled from the files: the slow-collect saw 2122 items in tests/unit/engine (4 selected + 2118 deselected) and the run saw 2121. The run's marker is "not extra_slow", and one test carries it: test_no_living_body_ends_a_kernel_run_above_max_hp (tests/unit/engine/test_health_never_exceeds_max_hp.py:51). 2122 - 1 = 2121 = 2118 passed + 3 skipped.
  2. The console line "(0 clean, 1 findings, 2 stop, 9 host busy...)" is a legend of exit codes, not counts (rpg-planner).
  3. report.md lists the three behaviour_kit helper shas as "absent"; the kitted change 9b06ac052 predates those files, so it should say "not present at <sha>" (rpg-planner).
  4. #1177 nit: the job template's exit 70/72 paths print no "HOST JOB ENDED" line.

## Files Changed
tools/test_architecture/behaviour_kit/{test_selector,tests_stage,pytest_parse}.py (new), config.py, default.yaml, model.py, report.py, stages.py, README.md; tests/tools/test_behaviour_kit_tests_stage.py (new), test_behaviour_kit_run.py; q94 section-3 fixture two_reds.out; ticket and staging artifacts.

## Completion Summary
The tests stage selects touched domains, collects and runs their @slow tests, compares reds with base, and STOPs when its @slow listing reads fewer ids than pytest selected. q131 and q144 are the host evidence; q131 found the empty-listing defect and q144 shows the fix on the run path.
