---
status: active
layer: performance
authority: P2
audience: agent
ticket_id: TCK-20261226-FIGHT-HEAVY-WORLDS-COST-MORE-PER-TICK-SINCE-THE-SCORED-BRAIN
phase: open
date: 2026-12-26
tags: [performance, combat]
---

# TCK-20261226-FIGHT-HEAVY-WORLDS-COST-MORE-PER-TICK-SINCE-THE-SCORED-BRAIN

## Title
Fight-heavy worlds cost more per tick than before the scored brain, and two slow performance tests no longer finish

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 4; src 0-150; layers 1

## Request Summary
Filed on the lead's finding of 2026-12-26. The slow run on main 19770e06f (run 51821315732) has two reds nobody owned; this ticket owns them.

## Scope
- Find which commit between da8b18ed7 and 19770e06f made fights slower per tick, and which reads carry the cost.
- Say what a fix would be and what it would save. The fix itself waits for the owner's word (see Out of Scope).
- Own the two reds until then:
  - `test_perf_combat[500]`, cut at the 600 s limit (it passed on da8b18ed7)
  - `test_perf_passive_scaling[1000]`, cut at the 600 s limit (it passed on da8b18ed7)

## Out of Scope
- No engine optimisation now: performance findings are flags only (#715 7277753834).
- No raised time limit and no smaller test to make them green.
- `test_perf_movement[5000]`, `test_perf_passive_scaling[5000]` and `test_behavioral_5k_regression`: already owned elsewhere.

## Acceptance Criteria
- [ ] The commit that brought the cost is named from a measurement: the same fight test on both commits, on the same machine, more than once each.
- [ ] The reads that carry the cost are named with their share (profile of one fight-heavy tick).
- [ ] Either a fix is proposed to the owner with its gain, or the cost is recorded as accepted.
- [ ] The two tests finish inside the limit, or their known-reds entry cites this ticket. The entries expire on 2027-01-09: testing-planner needs what this ticket found before then.

## Related Tickets
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (first suspect)
- TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT (adds one more company count per judgement)
- TCK-20261101-PERF-BENCH-KNOWN-REDS-PARKED-DURING-THE-PAUSE

## Related Docs
- docs/engine/performance_contract.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/decision/
- src/engine/power_judgement.py
- tests/perf/

## Assumptions / Open Questions
- That #1394 is the cause is a suspicion, not shown.
- Part of the difference may be the machine that ran the job: the two runs were not on the same one for certain.

## Durable state, lifecycle and clocks
None.

## Problem
Test times in the two slow runs, in seconds (previous main da8b18ed7, run 51796592944, then 19770e06f):

| test | before | now | times |
|---|---|---|---|
| perf combat, 50 bodies | 48 | 110 | 2.3 |
| perf combat, 100 bodies | 88 | 210 | 2.4 |
| perf combat, 500 bodies | passed | cut at 600 | |
| perf passive scaling, 1000 bodies | passed | cut at 600 | |
| perf strategic, 500 bodies | 116 | 191 | 1.6 |
| perf strategic, 1000 bodies | 353 | 567 (close to the limit) | 1.6 |
| perf resource, 500 | 88 | 133 | 1.5 |
| perf movement, 500 | 84 | 125 | 1.5 |

Tests with little fighting are up to 1.6 times slower too, so part of it may be the machine; the rest is specific to fights. The lead read the 95th percentile tick of the combat test as 1,207 to 2,730 ms (50 bodies) and 1,910 to 5,857 ms (100 bodies).

## Approach
Measure first: the combat test with 100 bodies on both commits, alternating, on one host, then bisect. Profile one tick on the slow side.

## Revert Path
Measurement only; nothing to revert until a fix is approved.

## Implementation Notes
_(not started)_

## Test Summary
_(not started)_

## Files Changed
_(not started)_

## Completion Summary
_(not started)_
