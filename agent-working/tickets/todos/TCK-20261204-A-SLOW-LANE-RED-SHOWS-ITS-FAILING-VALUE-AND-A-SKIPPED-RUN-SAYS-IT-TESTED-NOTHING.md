---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-A-SLOW-LANE-RED-SHOWS-ITS-FAILING-VALUE-AND-A-SKIPPED-RUN-SAYS-IT-TESTED-NOTHING
phase: open
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-A-SLOW-LANE-RED-SHOWS-ITS-FAILING-VALUE-AND-A-SKIPPED-RUN-SAYS-IT-TESTED-NOTHING

## Title
A slow-lane red shows its failing value in the check annotation, and a run whose suite was skipped says it tested nothing

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Request Summary
On 11-23 testing-planner filed four corpus grade-stability reds as `kind: flaky` in `tools/test_architecture/slow_known_reds.yaml` (ticket TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2):
- urban_political seed123 1000t social_economy;
- generated_frontier_3_42 seed123 200t combat_narrative;
- frontier_extended seed42 200t narrative;
- frontier_extended seed123 200t combat_progression_narrative.

The evidence was that they "fail and pass on the same sha". That was a misread. At 613a8365b, run 44947428405 failed, while run 44967781810 ended `success` only because the recency gate skipped the "Slow regression" job: it tested nothing. The same shape holds at c540a0b17 and 0c18f6151. Every run that actually tested is red, and the reds are deterministic RPG moves, now with rpg-planner (re-anchor or fix).

Two gaps in `.github/workflows/slow-regression.yml` let the misread happen, and they still hide the cause of any slow red from this host. The host cannot read job logs (TLS block) or download artifacts (blob 403). Only check-run annotations are readable.
1. A skipped run is a green `success` with no annotation saying the suite did not run.
2. A slow red carries no per-test annotation. `tools/ci_junit_summary.py` emits one `::error::` per failed testcase with its message (TCK-20260925-CI-JUNIT-FAILURE-ANNOTATIONS), but only `test.yml` calls it. The slow job's annotations read "Process completed with exit code N" plus the report's summary. So the pillar, measured value and anchor of a grade red are invisible here.

## Scope
1. `slow-regression.yml`: after each pytest step that writes a junit file under `reports/slow/` (slow_tests.xml, legacy_regression.xml and the corpus diversity step's file), run `tools/ci_junit_summary.py` on it with `if: always()` and the file guarded by existence. That gives one `::error::` annotation per failed testcase, with test id and message (for a grade test: the assertion's pillar, value and anchor). It also appends to the step summary, the same as `test.yml`. It runs for owned reds too: an owned red is still a red whose value someone needs to read.
2. The gate job, when it decides to skip the suite, prints `::notice title=slow regression skipped::main was tested recently at <sha> (run <id>); this run tested nothing`. The run's step summary says the same. The run's conclusion does not change.
3. A static workflow-shape test pins both: the summary call after each junit-writing step, and the gate's skip notice.

## Out of Scope
- The four entries' kind, note, owning ticket and expiry. That is an owner ask via lead-planner-u24, after rpg-planner's ruling.
- Re-anchoring or fixing the four tests (rpg-planner, under TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT or a sibling).
- The recency gate's own rule and the report's exit status. The tracker (#390) already never posted FIXED for a skipped run.
- GitHub's 10-annotations-per-step cap: past 10 reds, the rest stay in the step summary.

## Acceptance Criteria
- [ ] AC1: the slow workflow runs `ci_junit_summary.py` after every junit-writing pytest step (`if: always()`, existence-guarded), and the shape test pins it.
- [ ] AC2: a unit test feeds `ci_junit_summary.py` a junit file shaped like a corpus grade failure (an assertion message with pillar, value and anchor). It asserts that the `::error::` line carries the test id and that message, escaped.
- [ ] AC3: the gate's skip path prints the `::notice` naming the tested sha and run id. The shape test pins it.
- [ ] AC4: a slow run dispatched or scheduled after merge shows per-test annotations for its reds, readable through the check-run annotations API from this host. Record the run id and one annotation. If no run is red by then, record that and leave AC4 to the next red run.
- [ ] AC5: unit and static tests only, `-n 1`, and only on rpg-planner's host slot.

## Related Tickets
- TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (owns the four entries this misread produced)
- TCK-20260925-CI-JUNIT-FAILURE-ANNOTATIONS (the annotation emitter reused here)
- TCK-20261005-SLOW-REGRESSION-GATE-SKIPS-ITS-ONLY-TEST-STEP-ON-MAIN
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT (rpg-planner: the four reds)

## Related Docs
- `docs/guides/delivery_process.md` ("CI Failure Triage": the log-host block)

## Related Stored Artifacts
None.

## Related Code Areas
- `.github/workflows/slow-regression.yml`
- `tools/ci_junit_summary.py`
- the slow workflow shape test under `tests/static/`

## Assumptions / Open Questions
- Evidence: runs 44947428405 (failed at 613a8365b) and 44967781810 ("Slow regression skipped" at 613a8365b, conclusion success). testing-implementer's triage of 12-04 also covers c540a0b17 (44719325677 / 44824747079) and 0c18f6151 (44627250718 / 44628505414).
- testing-planner files and builds this. The workflow and `tools/ci_junit_*.py` are testing-owned.

## Durable state, lifecycle and clocks
None. CI output only.

## Problem
A skipped slow run looks green, and a slow red's value is unreadable from the dev host. Four reds were misfiled as flaky on 11-23 because of it.

## Approach
Reuse `ci_junit_summary.py` in the slow workflow, and add one notice on the gate's skip path. No change to the tests or to the report's verdict.

## Revert Path
Revert the workflow lines and the shape-test assertions. Nothing else depends on them.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
