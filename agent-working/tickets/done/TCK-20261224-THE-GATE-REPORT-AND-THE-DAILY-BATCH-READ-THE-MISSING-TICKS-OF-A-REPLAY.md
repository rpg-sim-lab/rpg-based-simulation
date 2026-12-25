---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-GATE-REPORT-AND-THE-DAILY-BATCH-READ-THE-MISSING-TICKS-OF-A-REPLAY
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-GATE-REPORT-AND-THE-DAILY-BATCH-READ-THE-MISSING-TICKS-OF-A-REPLAY

## Title
The gate report and the daily batch say when a replay is missing ticks

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R1

## Estimate
files 4; src none; layers 1

## Request Summary
Source: rpg-planner-ubuntu, 2026-12-24, after #1303 merged (476c04f5a). Status: ready once #1301 is on main (it adds the second reader).

A replay manifest now lists what is missing: `ticks_without_replay` (ranges and total), `unwritten_chunks`, and `metrics.evicted_events`. `replay_problem` in `tools/test_architecture/rpg_gate_cognition.py` reads only the status and the dropped events, so it measures a run whose ticks were lost while the governor was in SURVIVAL as if it were complete. `check_manifest` in `tools/test_architecture/nightly_batch_repeat.py` reads the same two fields; its count of the ticks catches a gap, but its message does not say why.

## Scope
1. One shared function that says why a replay is incomplete, or nothing. It reads the status, the dropped and evicted events, the ticks without a replay and the unwritten chunks.
2. `replay_problem` and `check_manifest` both use it.
3. A manifest without the new fields (a run older than #1303) is judged by the old two fields, and the text says that missing ticks cannot be seen.

## Out of Scope
- Any change in `src/` or to when the governor stops recording.
- Comparing chunk ranges of runs from before and after #1303: the old ranges are one off.

## Acceptance Criteria
1. For each cause there is a test: missing ticks, an unwritten chunk, evicted events, dropped events, a wrong status. The message names the cause and the number.
2. A complete manifest from a real short run (not a hand-written one) gives no problem.
3. A manifest without the new fields behaves as today.

## Related Tickets
- TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS (done)
- TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES

## Related Docs
- `docs/engine/contracts/replay_contract.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/rpg_gate_cognition.py`, `tools/test_architecture/nightly_batch_repeat.py`

## Assumptions / Open Questions
- Whether gate runs ever reach SURVIVAL is not known: they may run with a pinned governor. The check costs little either way.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
A run with missing replay ticks is measured as if it were complete (tools/test_architecture/rpg_gate_cognition.py:46).

## Approach
One shared completeness check that reads the manifest's new fields.

## Revert Path
Revert the commit.

## Implementation Notes
The shared function is `replay_incomplete` in tools/rpg_measure/replay_reader.py. It names every cause, not the first. A manifest without the new fields and with nothing wrong gives no problem, as today; the note that missing ticks cannot be seen is added only to a problem text.

## Test Summary
New tests in tests/unit/tools/test_replay_completeness.py, including a real 12-tick kernel run. No pytest run on the host: CI of testing's shared PR is the first run.

## Files Changed
tools/rpg_measure/replay_reader.py; tools/test_architecture/rpg_gate_cognition.py; tools/test_architecture/nightly_batch_repeat.py; tests/unit/tools/test_replay_completeness.py.

## Completion Summary
The gate report and the daily batch now say why a replay is incomplete, from one shared check.
