---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261203-AN-EVENT-SHAPER-DOCSTRING-SAYS-DEAD-BODIES-ARE-REMOVED-FROM-THE-STATE
phase: open
date: 2026-12-03
tags: []
---

# TCK-20261203-AN-EVENT-SHAPER-DOCSTRING-SAYS-DEAD-BODIES-ARE-REMOVED-FROM-THE-STATE

## Title
An event-shaper docstring says dead bodies are removed from the state, but nothing removes them

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Found by lane A while planning levelling step 3 (inspected on a0f5e471b). The docstring near src/observability/event_shapers.py:1357 says "dead entities are removed from entities/entities_remove entirely". Nothing in src fills StateUpdate.entities_remove: its only uses are the merge passthrough in src/core/updates.py and readers. Dead bodies stay in state.entities.

## Scope
Correct the docstring to match the source. If the shaper's logic relies on removal, say so in the ticket and file a behaviour ticket instead.

## Out of Scope
Any behaviour change.

## Acceptance Criteria
1. The docstring states what the code does.

## Related Tickets
TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS

## Related Docs

## Related Stored Artifacts

## Related Code Areas
src/observability/event_shapers.py; src/core/updates.py; src/engine/apply.py:290-294

## Assumptions / Open Questions
Inspected only.

## Durable state, lifecycle and clocks
None.

## Problem
A stale comment states a lifecycle the code doesn't have.

## Approach
Edit the docstring.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
