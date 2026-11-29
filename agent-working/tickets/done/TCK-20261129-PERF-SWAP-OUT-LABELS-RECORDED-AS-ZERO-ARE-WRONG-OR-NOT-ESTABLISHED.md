---
status: historical
layer: performance
authority: P2
audience: agent
ticket_id: TCK-20261129-PERF-SWAP-OUT-LABELS-RECORDED-AS-ZERO-ARE-WRONG-OR-NOT-ESTABLISHED
phase: done
date: 2026-11-29
tags: [performance]
---

# TCK-20261129-PERF-SWAP-OUT-LABELS-RECORDED-AS-ZERO-ARE-WRONG-OR-NOT-ESTABLISHED

## Title
Correct the swap-out labels that were recorded as zero by a faulty check

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Request Summary
The measurement kit read `vmstat`'s repeated header line as data, so it reported swap-out 0 for any run that reached the repeat (about 44 s at `vmstat 2`). Merged documents and an open ticket carry "swap 0" labels that are false or not established. lead-planner asked on 2026-11-29 for label corrections.

## Scope
Dated correction notes beside each affected label in `replay_write_path_design.md` (2a, 2b, 2c), `tick_cost_growth.md` (section 10, including the "pages/s" unit) and the observability cost ticket. Original text and every figure stay.

## Out of Scope
Re-measuring anything. Changing any swap rule or threshold. The sentence in `performance_optimization_decisions.md`, which goes in with the hash cadence PR. The measurement kit lives outside the repo.

## Acceptance Criteria
- [x] Each wrong label says what was recorded, what the kept `vmstat` files show, and that the values are unchanged and not re-established.
- [x] Where the files are gone, the note says the label is not established and does not say swapping happened.
- [x] The diff to the three documents only adds lines.

## Related Tickets
TCK-20261122-WHAT-OBSERVABILITY-COSTS-THE-TICK-RECORDING-ON-VS-OFF-ON-MAIN; TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK; TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE

## Related Docs
docs/plans/design_enhancement/performance_optimization/replay_write_path_design.md; docs/performance/tick_cost_growth.md

## Related Stored Artifacts
None in the repo.

## Related Code Areas
None.

## Assumptions / Open Questions
- Whether the swapping affected any timing is not known.
- The header position for the deleted `tick_cost_growth.md` logs is inferred from later logs on the same host.
- A push needs the owner's approval for the exact sha.

## Durable state, lifecycle and clocks
None: documentation only.

## Implementation Notes
Counts recomputed from the numeric rows of the kept `vmstat` files, leaving out the since-boot row. lead-planner recomputed the 2026-11-29 saving series; it had not redone the earlier series when this was drafted.

## Test Summary
Documentation only; no code test applies. Checked on 2026-11-30, after merging `origin/main` 318a5e311 into the branch:
- The diff to the three documents against `origin/main` removes no line.
- The fixed check (`vmstat_so.py`, outside the repo) re-read the kept `vmstat` files of the AC5, AC5 v5 and attribution series. Arms with swap-out and the largest samples match the notes: AC5 6 of 6 (78768 KiB/s); AC5 v5 2 of 4 long arms (A2 70986, B2 2), B1 and A1 none; attribution 6 of 7 (70984), the second no-stub arm none.
- The notes for deleted files were read against the second criterion: they say "not established" and do not say swapping happened.
- Registry no-drift test: run at close.


## Files Changed
- docs/performance/tick_cost_growth.md
- docs/plans/design_enhancement/performance_optimization/replay_write_path_design.md
- agent-working/tickets/todos/TCK-20261122-WHAT-OBSERVABILITY-COSTS-THE-TICK-RECORDING-ON-VS-OFF-ON-MAIN.md


## Completion Summary
Dated correction notes are in all three documents; no figure changed. Whether swapping affected any timing is still not known, and nothing was re-measured. `make knowledge-index-update` was not run: the Makefile says an index built in a worktree is not read.
