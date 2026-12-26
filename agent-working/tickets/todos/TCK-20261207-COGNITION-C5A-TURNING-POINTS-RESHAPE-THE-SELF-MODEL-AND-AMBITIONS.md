---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C5A-TURNING-POINTS-RESHAPE-THE-SELF-MODEL-AND-AMBITIONS
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-COGNITION-C5A-TURNING-POINTS-RESHAPE-THE-SELF-MODEL-AND-AMBITIONS

## Title
Cognition C5a: turning points are written, rebuild the self-model and reshape ambitions through a revision table

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
**Order in force since 2026-12-25** (owner #1093 8062534127, section A of `docs/plans/systemic_world/cognition_milestone_design.md`; it wins over the text below): slice 9. The table of events x ambition is built in slice 7; this ticket adds rows to it (near death, kin lost, first kill) and the self-model.

Slice C5a (design §5, §15.3, §15.11). Owner Q4.2 (a near-death can reorder ambitions) was answered yes.

Authority: owner placement and design answers on #1045: 7471392508 (cognition after M1, the designer drafts), 7471998475, 7472032053 and 7472081222. Design: docs/plans/systemic_world/cognition_milestone_design.md (v8; section A is new). Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202. Filed by rpg-planner on 2026-12-07. **Not dispatched until M1 ends**, except where rpg-planner pulls a C0 defect forward.

## Scope
1. Turning-point writers per design §15.3, with the TurningPointKind enum extended.
2. The event-driven self-model with built_tick and the can-beat table.
3. The revision table, key-checked.
4. Cut the old turning-point goal bias.

## Out of Scope
- The judge_power internals (C5b).

## Acceptance Criteria
- Turning points are non-zero on the gate worlds.
- Measure M6 (divergence over time) is read.
- The bias cut is measured separately.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261207-COGNITION-C3-BODIES-HOLD-AMBITIONS-AS-VECTORS-SCALED-BY-ABSTRACTION

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/plans/systemic_world/roadmap.md §12.3
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md
- /mnt/data2/rpg-measure/cognition_part_a/architecture_review_cognition_design_v5.md

## Related Code Areas
- src/core/strategic.py, self_model_phase, combat, evolution and lifecycle writers

## Assumptions / Open Questions
- Line numbers in the design are on origin/main 40f51a393: re-check them at plan time.
- Its own plan.md before code. Pushes and evidence follow today's rules (#1093 8024911069, 8055495132), not the S9/S10 steps named in older text.
- **No off switch** (owner #1093 8024911069, 2026-12-24): this ships without a default-OFF flag. A broken step is fixed forward or reverted in git. This replaces design section 15.6 and every flag line in this ticket's earlier text.
- Test pins are rpg-planner's decision (#1045 7580614369); loosening a gate is an owner ask through the lead. Any ceiling raise names its retiring ticket.
- Bible chapter, parity ledger ids and divergence entry in the same change (design §15.7).
- Checkpoint and canonical rules from design §15.2. Determinism and sub-ids from design §15.1.

## Durable state, lifecycle and clocks
Turning points, tp_watermark, built_tick (design §15.2).

## Problem
The growth loop never feeds back.

## Approach
Event-driven writers.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Carried From Closed Tickets
- Carries TCK-20261207-TURNING-POINT-WRITERS-HAVE-NO-CALLER-AND-THE-CONTRACT-BETRAYAL-BRANCH-IS-UNREACHABLE: confirm the zero count of turning-point writes from a real run, rewrite the writers under the recorded ruling, and test the contract-betrayal branch or remove it.
