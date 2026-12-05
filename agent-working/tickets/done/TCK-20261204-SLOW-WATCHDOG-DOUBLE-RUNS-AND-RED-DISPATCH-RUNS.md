---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261204-SLOW-WATCHDOG-DOUBLE-RUNS-AND-RED-DISPATCH-RUNS
phase: done
date: 2026-12-04
tags: [testing]
---

# TCK-20261204-SLOW-WATCHDOG-DOUBLE-RUNS-AND-RED-DISPATCH-RUNS

## Title
A Slow regression run dispatched by the watchdog is often followed by a late scheduled run on the same head, and the dispatched run is red where the scheduled one is green

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
The owner routed this follow-up on #715 7300332288 item 4. Filing it is part of closing `TCK-20261008-SLOW-REGRESSION-SCHEDULE-WATCHDOG`. The ubuntu lead made two observations:
- (a) Double runs: a watchdog-dispatched run, then a late scheduled run on the same sha. This happened on 11-28 at 21:05 and 21:52, on 11-29 at 10:43 and 10:57, and on 11-30 at 11:54 and 12:16 UTC.
- (b) Dispatched runs fail where the scheduled run passes. One example is 46413614952, which failed at the step "Report failing-set changes". The cause was not checked.

testing-planner (ubuntu) checked both through the GitHub API on 2026-12-04. Neither shows a defect.

## Scope
1. Record the findings below.
2. Put the disposition to the owner through lead-planner. The recommendation is to close this ticket with no change.

## Out of Scope
- The cron, the 10 h watchdog rule, the gate's skip rule and the known-reds file.
- The suite's own reds. They belong to their owning tickets and to the deferred SimQ drift.

## Acceptance Criteria
1. The findings are recorded with run ids.
2. The owner has decided on the disposition: close with no change, or a named change.

## Related Tickets
- TCK-20261008-SLOW-REGRESSION-SCHEDULE-WATCHDOG (closed by the same change)
- TCK-20261204-A-SLOW-LANE-RED-SHOWS-ITS-FAILING-VALUE-AND-A-SKIPPED-RUN-SAYS-IT-TESTED-NOTHING (#1056: adds the skip notice)
- TCK-20261009-SLOW-REGRESSION-OFF-HOUR-AND-SKIP-UNCHANGED-MAIN (the gate)

## Related Docs
- `.github/workflows/slow-regression.yml` (header comment, gate job)
- `tools/test_architecture/slow_regression_watchdog.py` (module docstring: the 10 h derivation)

## Related Stored Artifacts
None.

## Related Code Areas
- `.github/workflows/slow-regression.yml`
- `.github/workflows/slow-regression-watchdog.yml`
- `tools/test_architecture/slow_regression_gate.py`

## Assumptions / Open Questions
- Each dispatched run is linked to the watchdog by event `workflow_dispatch` and actor `github-actions[bot]`. Only 46563015477 is tied run-by-run to its watchdog run (46562990831).
- Open (owner): close with no change (recommended), or change something named in the Approach.

## Durable state, lifecycle and clocks
None. CI runs only.

## Problem
The double runs look like wasted runner time. The red-versus-green pairs look like a fault in the dispatch path.

## Approach
Findings, all read on 2026-12-04:
- (b) is not a dispatch fault. In each pair, the later scheduled run's `Slow regression` job concluded `skipped`. That happened in 46193772861, 46254825237 and 46416965902. The gate job decided `skip` because the dispatched run had just tested the same head. The scheduled run is green because it tested nothing.
- The dispatched run 46413614952 is red because of real suite reds. Its report step annotation reads "6 failing test(s) with no known-reds entry (UNOWNED)". The list includes `test_population_pressure_region_responds_to_real_births` and corpus grade-stability guards. The step exits 1 on any unowned red, as designed.
- (a) costs about one gate job per pair, not a second suite run. The dispatched run tests the head that the late slot would have tested. The late slot then skips. Since 11-24, 6 of the 8 bot-dispatched runs were followed by a skipped scheduled run on the same head.
- Why the pairs happen: since 11-20, scheduled runs start about every 12 h, at about 10:30–12:30 and about 20:40–23:40 UTC. Of the 4 cron slots (`41 2,8,14,20 * * *`), the 02:41 and 14:41 slots mostly do not appear. When one is dropped, the watchdog dispatches 10 h after the last run. That is usually 15 to 50 minutes before the next late slot arrives. The watchdog is filling the dropped slot, as its AC3 says ("one extra run per dropped slot, which replaces the dropped run").
- The earlier misreading of a skipped run as green is already handled by #1056. Its notice and step summary say the run tested nothing and name the run that last tested the head.

Recommendation: close with no change. Optional changes, not recommended:
- Move the cron to 2 slots that GitHub keeps, so the watchdog fires less often. This needs an owner decision on D2 (the cadence).
- Make a gate-skipped run carry the verdict of the run that last tested its head. That changes the reporting path for little gain over the #1056 notice.

## Revert Path
Ticket only. Delete this file to revert.

## Implementation Notes
No change. Closed on the findings in Approach.

## Test Summary
No code change and no tests run. The evidence is GitHub API reads of runs 46189810344, 46193772861, 46253703899, 46254825237, 46413614952, 46416965902, 46562990831 and 46563015477.

## Files Changed
- `agent-working/tickets/todos/TCK-20261204-SLOW-WATCHDOG-DOUBLE-RUNS-AND-RED-DISPATCH-RUNS.md` (this ticket)

## Completion Summary
Closed with no change. Owner: "Close, no change (Recommended)" (#1045 7417934176 item 2). The late scheduled runs skip the suite, which costs one gate job per pair. The red dispatch run 46413614952 is a real, owned red.
