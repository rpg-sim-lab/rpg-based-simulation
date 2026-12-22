---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261220-THE-BEHAVIOUR-KIT-REPORT-SAYS-WHAT-RAN-FROM-THE-RUN-OUTPUT-AND-READS-PLAINLY
phase: done
date: 2026-12-20
tags: [testing]
---

# TCK-20261220-THE-BEHAVIOUR-KIT-REPORT-SAYS-WHAT-RAN-FROM-THE-RUN-OUTPUT-AND-READS-PLAINLY

## Title
The behaviour kit report says what ran from the run output and reads plainly

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Filed by testing-planner from #1180's follow-up list (review 7888088468, rpg-planner's q144 notes, #1177's review nit); parked behind the ruff-row hotfix and the spy-library plan. The kit report has four small wording and evidence gaps found in q131/q144.

## Scope
**Pickup before M1 closes (testing-planner, 2026-12-22): items 1 and 4 only.** Basis: M1 behaviour PRs must carry one standard kit run that includes the touched-domain @slow tests (#1093 7836193209 item 1), so this is a follow-up M1 kits need, inside #1093 7609112756. Item 1: the report says "@slow tests that ran" from a collect-only list, so it can claim evidence that was never produced. Item 4: exits 70 and 72 end a host job with no end line for the queue's readers. **Items 2, 3 and 5 are wording and cleanup, no exception covers them: HELD until M1 closes.** The closing PR moves them to a held follow-up ticket.

1. N1: "@slow tests that ran" (report.py:42, :72) is the collect-only list. Read each slow id's outcome from its group's -v .out; the block shows collected vs ran, and an id that was collected but has no outcome line is a STOP.
2. The console line "(0 clean, 1 findings, 2 stop, 9 host busy...)" reads as counts; label it as the exit-code legend.
3. report.md writes "absent" for a helper file missing at the kitted head; write "not present at <sha>".
4. The job template's exit 70/72 paths print no "HOST JOB ENDED" line; print it on every exit path.
5. #1182 review N1: `parse_ruff` (static_stage.py) has no production caller after #1182; remove it and point tests/tools/test_behaviour_kit_parts.py at `parse_ruff_values`.

## Out of Scope
Selection rules; the ruff matcher (TCK-20261220-THE-BEHAVIOUR-KIT-STATIC-STAGE-MATCHES-RUFF-ROWS-WITHOUT-THEIR-NUMBERS-SO-AN-IMPROVED-ROW-IS-NOT-NEW).

## Acceptance Criteria
- AC1: a fake run where a collected slow id has no outcome line is a STOP; a full one shows "collected N, ran N".
- AC2: HOST JOB ENDED on exits 70 and 72 is pinned by a test. (Held with items 2 and 3: tests for the legend line and the "not present at" wording.)
- AC3: CI green on the branch (no src import: CI instead of a host slot).

## Related Tickets
TCK-20261222-THE-BEHAVIOUR-KIT-WORDING-GAPS-AND-ITS-UNUSED-RUFF-PARSER-ARE-CLEANED-UP-AFTER-M1 (filed by this ticket; held items 2, 3, 5).
TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE (#1180); TCK-20261220-THE-BEHAVIOUR-KIT-RENDERS-EACH-HOST-JOB-SCRIPT-FROM-ONE-REVIEWED-TEMPLATE-AND-ITS-PARAMS (#1177).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/behaviour_kit/{report.py,tests_stage.py,cli.py,templates/host_job.sh.tmpl}; tests/tools/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
tools/test_architecture/behaviour_kit/report.py:42 titles the collect-only ids "@slow tests that ran", so "ran" is inferred, not read; three more report lines mislead a reader.

## Approach
Read outcomes from the group .out files; fix the three wordings.

## Revert Path
Revert the PR.

## Implementation Notes
- Items 1 and 4 only. Items 2, 3 and 5 moved to TCK-20261222-THE-BEHAVIOUR-KIT-WORDING-GAPS-AND-ITS-UNUSED-RUFF-PARSER-ARE-CLEANED-UP-AFTER-M1 (held until M1 closes).
- Item 1: `pytest_parse.outcomes` reads each collected id's status from the group `-v` outputs. SKIPPED is counted apart from "ran"; XFAIL and XPASS ran. An id with no line is a STOP. A stage that stopped before reading says "outcomes not read".
- Item 4: only the exit 70 and 72 lines lacked the end line. The other exits, the #1204 override step included, already print it; a test now pins that for every `exit` in a render.
- Pin change (dispatched item 4 changes the template): the golden render and `OLD_BODY_SHA` in `tests/tools/test_behaviour_kit_job.py` were regenerated; the golden diff is the two exit lines and the template sha.


## Test Summary
- CI on #1210 (no `src` import, so CI replaces a host slot): every test lane that ran passed, tools a-e and f-z included.
- Read-only check against real kit output: every per-test line of a 5998-id run is read, and the 4 slow ids of a second run; the exit 70 and 72 paths were run with a stub gate and end with the end line.


## Files Changed
- tools/test_architecture/behaviour_kit/{pytest_parse,model,tests_stage,report}.py, templates/host_job.sh.tmpl, README.md
- tests/tools/test_behaviour_kit_{tests_stage,job}.py, fixtures/behaviour_kit/job/kit.golden.sh
- docs/plans/test_architecture/standard_behaviour_kit.md


## Completion Summary
The kit report now says collected vs ran from the run output and stops on a collected @slow id with no outcome line; job exits 70 and 72 print the end line. Items 2, 3 and 5 are held in a follow-up ticket.
