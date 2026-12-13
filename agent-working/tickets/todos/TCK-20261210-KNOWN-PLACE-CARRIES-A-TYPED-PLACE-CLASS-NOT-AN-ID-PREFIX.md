---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-KNOWN-PLACE-CARRIES-A-TYPED-PLACE-CLASS-NOT-AN-ID-PREFIX
phase: open
date: 2026-12-10
tags: [cognition]
---

# TCK-20261210-KNOWN-PLACE-CARRIES-A-TYPED-PLACE-CLASS-NOT-AN-ID-PREFIX

## Title
A known place carries an explicit typed place class instead of the class being read from its id prefix

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Cognition-milestone backlog, low priority. A readability follow-up from the S2a PR #1087 (merged as cbe8613c4). Owner OK "good" on 2026-12-10, logged at #1045 7573246480 by lead-planner-u24; the source is the lead's review plus an external AI review the owner pasted. Filed by rpg-planner after the merge.

Today, on origin/main cbe8613c4 (inspected), `KnownPlace` (src/core/cognition.py:304) has no class field. A place's class (building, resource_node, carcass) is read from its `place_id` prefix through `PLACE_ID_PREFIX` (l.352), and `known_places_of` filters with `startswith`.

## Scope
1. A typed place-class enum, and a field on KnownPlace that the writer sets.
2. Readers filter by the field, not by the prefix.
3. The id prefix stays as the id format, or plan.md says why it changes.
4. The field is a save-format change: an append that the checkpoint schema check accepts only with a row, plus its canonical-dict effect (design §15.2). It goes by the heavy route.

## Out of Scope
- The small R1 changes (TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT).
- New place classes.

## Acceptance Criteria
- KnownPlace has a typed class field; no reader parses the id to find the class.
- The checkpoint and schema row is added; old saves load (an append).
- Any proof-digest move is named and approved by the owner before code; otherwise digests are equal (S9 equality run).
- Bible 04, the parity ledger row and the mechanisms.yaml known_places entry match.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1 (parent backlog)
- TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT (R1)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/engine/deterministic_execution.md (canonical-dict precedents)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES/

## Related Code Areas
- src/core/cognition.py (KnownPlace, PLACE_ID_PREFIX, the readers), src/engine/known_places.py (the writer), the checkpoint schema

## Assumptions / Open Questions
- Whether the canonical dict gains the field: if it does, every proof digest with a known place moves. That is an owner ask, listed before code.
- Not dispatched until the cognition milestone orders it.

## Durable state, lifecycle and clocks
Adds one durable field to KnownPlace. It is written by the known-places phase only, has the place's lifetime, and is saved in checkpoints (append).

## Problem
A place's class is a string-prefix convention on its id, not a typed field.

## Approach
Add a typed field, set it at the writer, and read it in place of the prefix, as a save-format append.

## Revert Path
Revert the commit; old saves without the field still load.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
