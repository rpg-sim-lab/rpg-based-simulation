---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-FOUR-TEST-GUARDS-CANNOT-SEE-A-STRAY-WRITE-INTO-THE-MONITORING-STORE
phase: open
date: 2026-12-24
tags: [agent-monitoring, testing]
---

# TCK-20261224-FOUR-TEST-GUARDS-CANNOT-SEE-A-STRAY-WRITE-INTO-THE-MONITORING-STORE

## Title
Four test guards that compare the real monitoring files cannot see a stray write into the host's monitoring store

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Found on 2026-12-24 while building criterion 10 of TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY; rpg-planner, who owns the test files, asked for this ticket as a condition of its yes. After the flip, tool rows go to `<git-common-dir>/agent-monitoring/only/`. Criterion 10 makes the code under test write to the git shards, where these guards look. A stray write that goes to the store by another way stays unseen in four of the seven guards: every session on the host writes to the same store, and such a row carries nothing that tells it from another session's row, so comparing the store before and after would fail at random.

## Scope
1. Let a test give the code under test a store of its own, for example one environment variable that `tools/agent-monitoring/monitoring_store.py` reads for the store's folder. The implementer proposes the form first.
2. The four guards run the code under test with such a store and assert that it stays empty: `tests/agent_replay/test_no_mutation_snapshot.py` and the conftest of `tests/agent_codex_pilot_executor/`, `tests/agent_codex_realrepo_pilot_harness/` and `tests/agent_codex_posttool_adapter/`.

## Out of Scope
The three guards that already check the store by provider or run id; what the store writes in normal use; any change for sessions that do not set the variable.

## Acceptance Criteria
1. In each of the four folders, one stray `tools` row written in store mode by the code under test turns the guard red (a throwaway mutation, output kept).
2. The guards stay green while another process appends rows to the host's real store.
3. With the variable unset, every row goes where it went before, shown by a test.
4. The variable is set for the code under test only, never for the whole test session.

## Related Tickets
Came out of TCK-20261219-SEAT-COMMUNICATION-EPIC; no longer part of it since 2027-01-02, as its text already said "not needed for the flip". TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY (criterion 10; must be merged first).

## Related Docs
docs/agent-monitoring/README.md (Host store for hook-written rows)

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/monitoring_store.py, tests/agent_replay/, tests/agent_codex_pilot_executor/, tests/agent_codex_realrepo_pilot_harness/, tests/agent_codex_posttool_adapter/

## Assumptions / Open Questions
Owner: agent-working-planner-u24 (agreed with agent-working-planner, 2026-12-24: no implementer free on ubuntu). Starts after the W52 close. rpg-planner owns the test files and agrees to the changes there first.

- The test folders are rpg-owned: rpg-planner's yes of 2026-12-24 covers the flip PR only, so ask again before editing them.
- A write that bypasses `monitoring_store.py` and names the real store path itself stays unseen. No such writer is known.
- After the epic's main pieces; not needed for the flip.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
A test that leaks a row into the host's store would pollute the measurements, and these four guards would stay green.

## Approach
Give the code under test a private store, so an empty store is the proof and other sessions cannot disturb it.

## Revert Path
Revert the commit; the guards check the git shards only, as after the flip.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
