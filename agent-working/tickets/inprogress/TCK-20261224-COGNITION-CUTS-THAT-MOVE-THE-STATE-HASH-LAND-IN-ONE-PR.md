---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
phase: inprogress
date: 2026-12-24
tags: [cognition, feature-flags]
---

# TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR

## Title
The approved cognition cuts that change the state hash land together, so it moves once

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 25; src 300 or more lines; layers 4

## Request Summary
The owner approved the verdicts on 2026-12-24 (#1093 8026826158, answers 5 to 8). Item ids are those of the inventory and the verdict table stored with TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS. The state hash may change once for these cuts, in one PR.

## Scope
1. **Flags with stored data:** F5 (memory update; whole, with P19, P21 and the reader in the adventure scorer) and F13 (habit bias, with the habit memory it writes).
2. **Unread fields and models:** P14 to P18, P20, P22, P24.
3. **P27, the perception model:** the model, its update phase, its filter service and its record types.
4. P28, P29 or P30, if removing the field moves a hash; otherwise it belongs to TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE.
5. **The role model record** (owner #1093 8122652005, changes the earlier verdict on F15 and P26: the character building design replaces it with "the admired one"): `RoleModelBundle`, `RoleModelSelectionPhase`, `RoleModelImitationService` and the flag `ENABLE_ROLE_MODEL_IMITATION` (off).
6. **The empty memory shells** (owner #1093 8138663775, step 1 of docs/plans/systemic_world/memory_foundation_design.md): the per-person debt, fear and importance; the betrayal lists; the fondness for places; the stored guesses (hypotheses) and their candidate search zones. Not cut: "how well I know it" and "sworn enemy" (they have readers and become part of the card in step 2a).
Each cut also removes its tests, its checkpoint fields, its row in the feature flag guide and any profile or world setting that names it.

## Out of Scope
- The cuts in TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE.
- P7, P23 and P31: cut inside their own slices (C5a, C2).
- The seven reworks.
- Any behaviour from the scored brain's first slice.

- The boredom field and its raises, fade and tax on goal scores: left alone here. Weariness reuses the field, and removing the old uses is a behaviour PR of its own (cognition amended build order, 2026-12-25).

## Acceptance Criteria
- A name search finds no reader, writer, profile key, world setting or test left for any item in Scope.
- The PR names each cut that moves the hash. Before the merge, one real-kernel scenario with default flags gives equal hashes after the removed fields are projected out of the old state, so nothing but the fields moved.
- A checkpoint written before the change still loads.
- Mechanisms rows are removed or corrected; the parity rows are listed for the milestone update.

## Related Tickets
- TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS
- TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE
- TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-CHECKS-ITS-OWN-CLASS-NAME-AS-AN-ATTRIBUTE (closes with P22)
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA
- TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY

## Related Docs
- docs/guides/feature_flags.md
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/cognition_milestone_design.md section 7
- docs/plans/systemic_world/memory_foundation_design.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS/inventory.md and verdicts.md

## Related Code Areas
- src/core/cognition.py, src/core/strategic.py, src/domains/memory/, src/domains/perception/, src/domains/adventure/scoring.py, src/engine/pipeline.py, src/engine/movement.py, src/engine/tactical.py

## Assumptions / Open Questions
- Cognition code: not dispatched until the merges named in #1093 8024823309 are done.
- It lands before or after PR 1 of the scored brain's first slice, never mixed with it (owner answer 7).
- Evidence for "no reader" is a read of the code, not a run. Repeat the search at plan time.
- F5 and F13 are off by default, so default worlds should behave the same; the scenario checks it.

## Durable state, lifecycle and clocks
Removes durable fields. The plan lists, per field, its checkpoint, state hash and merge entries.

## Problem
Fields and models that nothing reads sit in every body's state and hash, and new cognition work risks building on them.

## Approach
One commit per item group, so a wrong cut is easy to find; plan.md first, with the per-field table.

## Revert Path
Revert the squash commit. The hash moves back.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Carried From Closed Tickets
- Carries TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-CHECKS-ITS-OWN-CLASS-NAME-AS-AN-ATTRIBUTE: item P22: the canonical dict must not check its own class name as an attribute; round-trip test passes, and any moved hash or pinned fixture is an owner ask.
