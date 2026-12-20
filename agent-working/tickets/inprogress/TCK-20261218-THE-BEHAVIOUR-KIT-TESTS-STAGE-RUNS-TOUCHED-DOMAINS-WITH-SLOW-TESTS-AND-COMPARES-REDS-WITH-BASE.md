---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE
phase: open
date: 2026-12-18
tags: [testing, architecture]
---

# TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE

## Title
The behaviour kit tests stage runs touched domains with slow tests and compares reds with base

## Status
OPEN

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
## Files Changed
## Completion Summary
