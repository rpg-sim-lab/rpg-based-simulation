---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP

## Title
Every goal choice is traced with the winner, its runners-up and their scores: check what the existing decision trace covers and build only the gap

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
Cognition part A4, on lane C. The brief said only adventure routes are traced. lead-planner-u24 corrected that at #1045 7471427457: src/observability/cognition/decision_trace_writer.py:118-137 writes runner_up_scores (the winner plus 2 runners-up) to decision_trace.jsonl. That was TCK-20260627-P1H-GOAL-RUNNERUP, INFRA-211. The equality replay lacked it because that run didn't write decision_trace.jsonl.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
1. **Check first (rpg-planner's read, before any code):**
   - which observability mode or setting writes decision_trace.jsonl;
   - whether it covers every goal choice, every tick, every body, or only some paths;
   - whether the gate-world runs and replays can turn it on;
   - what it costs.
2. Build only what's missing, report-only and off by default. For example, a mode that the A1 and A3 runs can switch on, or coverage for choices the writer skips today.
3. If nothing is missing, close it as covered, with the read as evidence.

## Out of Scope
- Any change to goal scoring.
- Turning the trace on by default.

## Acceptance Criteria
- The read is written up with file:line: the modes, what's covered, the cost.
- Either the gap is built, off by default, with tests (trace on vs off gives an equal state hash on one gate world, under an S9), or the ticket closes with the read.
- A1 can read the trace.

## Related Tickets
- TCK-20260627-P1H-GOAL-RUNNERUP (done)
- TCK-20260703-SIMQ-UPLIFT3-GOAL-TRACE (closed as duplicate)
Part A siblings:
- TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
- TCK-20261207-TRIAL-RUNS-WITH-EVERY-OFF-FEATURE-FLAG-ON-ONE-GROUP-AT-A-TIME
- TCK-20261207-EVERY-GOAL-CHOICE-IS-TRACED-WITH-ITS-RUNNERS-UP
- TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT
- TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING

## Related Docs
- docs/observability/ (decision_trace_contract)
- parity ledger INFRA-211
- docs/audits/D15_entity_decision_inspection.md Gap 1

## Related Stored Artifacts
- none

## Related Code Areas
- src/observability/cognition/decision_trace_writer.py
- the brain's goal-choice step (execute_brain)

## Assumptions / Open Questions
- Host: every run, including a read-only script that imports src, needs an S9 recorded by lead-planner-u24 first and rpg-planner's HOST GO. Only one heavy job runs at a time, RPG first, and no pytest runs during a measurement run. Every push needs an S10. Part A is scheduled behind M1 item 4 (owner answer 1).

## Durable state, lifecycle and clocks
A trace file per run, if enabled. No durable sim state.

## Problem
Reviews need to know why each goal won. A trace exists, but it's unclear when it's on and what it covers.

## Approach
Read first; build only the gap; off by default.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
