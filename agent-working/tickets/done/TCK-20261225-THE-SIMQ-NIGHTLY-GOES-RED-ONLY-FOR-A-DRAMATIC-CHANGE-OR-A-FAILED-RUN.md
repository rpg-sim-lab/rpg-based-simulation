---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-SIMQ-NIGHTLY-GOES-RED-ONLY-FOR-A-DRAMATIC-CHANGE-OR-A-FAILED-RUN
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-SIMQ-NIGHTLY-GOES-RED-ONLY-FOR-A-DRAMATIC-CHANGE-OR-A-FAILED-RUN

## Title
The SimQ nightly goes red only for a dramatic change, a failed run or a missing night to compare with

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 5; src none; layers 1

## Request Summary
Source: owner decision #1093 8052442722, point 1 (2026-12-25). Status: ready.

The nightly went red on every score move, so it was red most nights. An old score is not a target. The nightly now looks for large changes only.

## Scope
1. Compare tonight with the night before, on the keys that have a pin and ran without a failure on both nights. For each pillar:
   - **data lost:** among the runs that had data, at least half have none tonight. If fewer than 10 had data, all of them must have lost it;
   - **grade moved:** among the runs with data on both nights, at least half moved by one grade or more in the same direction. This needs 10 or more such runs.
2. The night is red only when this rule fires, when a run with a pin failed, or when there is no night to compare with because the lookup failed.
3. The report starts with the reason for a red night: pillar, rule, how many runs of how many. The lists of moves and the list of merges stay, under a heading that says they raise no alarm.
4. The rolling issue follows the new verdict. It opens or updates on a red night, not on a move.
5. The red demo of a dispatch (`inject_fixture`) changes a whole pillar, so that the new rule fires.
6. The two limits (half; 10 runs) are named constants with the owner id beside them.
7. The workflow header, the input description and the SimQ audit guide say what red means now.

## Out of Scope
- The start time of the nightly (rpg-planner).
- Pins, weights, scorers, and any change in src/, data/ or config/.
- The rule for a mechanic that no longer happens in any world (daily batch, later).

## Acceptance Criteria
1. Tests at the limits: just under half and exactly half, for both rules; 9 and 10 runs; half up and half down does not fire.
2. A test shows that many single moves and status changes under the limits leave the night green and stay listed.
3. A test shows that a failed run with a pin, and a failed lookup, are still red; a failed run without a pin is not.
4. The saved nights of 12-21 to 12-24 give no red from the rule. The ticket says which files were read.
5. A made-up night where COMBAT has no data, and one where SOCIAL is one grade lower everywhere, are red.
6. One dispatch with `inject_fixture` is red for the rule, and one without it is judged by the rule. The same dispatch can serve AC4 of the long-keys ticket.

## Related Tickets
- TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE
- TCK-20261225-THE-SIMQ-NIGHTLY-ALSO-RUNS-THE-200-TICK-KEYS-AT-1000-TICKS-WITHOUT-PINS

## Related Docs
- `docs/simulation_quality/audit_workflow.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/rpg_measure/simq_nightly.py`
- `.github/workflows/simq-nightly.yml`

## Assumptions / Open Questions
- Known limit, told to the owner: a slow slide over several nights does not fire. On 12-24, SURVIVAL lost its data in 8 of 23 runs, and that night stays green under this rule.
- Measured before filing on 13 saved runs, all 78 pairs: no red; the highest shares were 40% (data lost) and 34% (grade moved).

## Durable state, lifecycle and clocks
None.

## Problem
Every game change moves scores, so an alarm on each move says nothing.

## Approach
Judge whole pillars over all runs, and keep the single moves as a list.

## Revert Path
Revert the commit. The rows file keeps its form, so the old verdict works on it again.

## Implementation Notes
Changed at review (testing-planner): scope 2 is widened to the owner's words. No earlier night at all (lookup found none) is red too, with its own
reason; that night still uploads its rows, so it is not treated as a failed lookup.
`dramatic_changes` judges per pillar over the anchored keys that failed on neither night. A run without data before is not counted; a key or
pillar missing tonight is already a run failure. The rolling issue tracks `pillar/(all keys)/rule` and `key/(all)/failure`; moves and status flips are
no longer tracked, so a green night closes it. The demo takes the data of the pillar with the most scored pinned rows.

## Test Summary
Host job q535 at b756e6eb6: the three SimQ nightly test files, 70 passed. Saved nights (AC4): the `rows-0.json` to `rows-3.json` of the four scheduled main
runs 50841465212 (12-21), 51083178143 (12-22), 51353340206 (12-23) and 51602940666 (12-24), all six pairs: the rule fired on none (891 rows and no
failed run in each later night; 24 to 226 new moves). Made from 12-24 (AC5): COMBAT with no data is red (45 of 45 runs), SOCIAL one grade lower is
red (69 of 69). AC6 is below.

AC6: the dispatch without the fault is 51713712271 (c2407d2ca): green under the rule, with 82 new moves, 25 status flips and 159 known moves, all only
listed; the old rule would have been red. No second dispatch was made (testing-planner): host job q550 ran the compare step of that run again at
c2407d2ca on its shard rows, with run 51602940666 as the earlier night. Without `--inject-fixture` the result equals the run's own `result.json`; with
it the night is red for the rule only (NARRATIVE data-lost, 72 of 72 runs; no run failure) and the report starts with that reason. So the red side of
AC6 is shown on the run's data on this host, not by a GitHub dispatch.

## Files Changed
- `tools/rpg_measure/simq_nightly.py`
- `.github/workflows/simq-nightly.yml` (header and input description only)
- `tests/tools/test_simq_nightly.py`, `tests/tools/test_simq_nightly_issue.py`
- `docs/simulation_quality/audit_workflow.md`

## Completion Summary
The SimQ nightly is red only for a dramatic change per pillar, a failed pinned run, or no earlier night to compare with; moves are listed only.
