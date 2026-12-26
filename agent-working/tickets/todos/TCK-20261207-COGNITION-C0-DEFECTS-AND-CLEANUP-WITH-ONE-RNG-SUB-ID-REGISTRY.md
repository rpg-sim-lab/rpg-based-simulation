---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C0-DEFECTS-AND-CLEANUP-WITH-ONE-RNG-SUB-ID-REGISTRY
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-COGNITION-C0-DEFECTS-AND-CLEANUP-WITH-ONE-RNG-SUB-ID-REGISTRY

## Title
Cognition C0: fix the dead cognition paths and add one RNG sub-id registry, with no behaviour change

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Request Summary
**Order in force since 2026-12-25** (owner #1093 8062534127, section A of `docs/plans/systemic_world/cognition_milestone_design.md`; it wins over the text below): the RNG sub-id registry (scope 1) must land before slice 6, whose draws use it; D-b (which paused project resumes) moves into slice 5. The rest may run beside any slice. The boredom record is not part of the clean-up.

Slice C0 (design §9 item 1, §15.1). No new behaviour. It also carries the architecture re-check's RNG gaps as hard conditions (#1045 7472411202).

Authority: owner placement and design answers on #1045: 7471392508 (cognition after M1, the designer drafts), 7471998475, 7472032053 and 7472081222. Design: docs/plans/systemic_world/cognition_milestone_design.md (v8; section A is new). Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202. Filed by rpg-planner on 2026-12-07. **Not dispatched until M1 ends**, except where rpg-planner pulls a C0 defect forward.

## Scope
1. **The RNG sub-id registry** (design §15.1): one constants module for every sub_id, existing and new. It holds the block sizes, which are tested.
2. Close or fold in the C0 defect tickets listed below, each by its own ruling.
3. Move the power curve constants (power.py:34-43) to data, hash-neutral.
4. Prepare the CommittedIntention retirement plan (D-c). The slot stays, deprecated, and is emitted exactly as today.

## Out of Scope
- Any behaviour change. Each defect fix that changes behaviour is measured under its own ticket.

## Acceptance Criteria
- **RNG registry test, HARD conditions** (architecture re-check 7472411202):
  1. the scan covers all five draw methods (get_float, get_int, choice, weighted_choice, sample), by position and by keyword;
  2. every call that omits sub_id is registered as an explicit default-0 block;
  3. the id-disjointness check covers runtime-allocated entity ids, with an asserted ceiling below the resource id base of 10000, or keys every WORLD tick-0 id.
  If these can't be met, STOP and report to rpg-planner.
  C0's plan.md must state each of the three conditions with its test before Implement (lead-planner-u24, 2026-12-07: no v8; these are verification and keying details).
- The block sizes are tested from dataclasses.fields, base + size ≤ next base.
- Gate-world state hashes are unchanged: a twin.

## Related Tickets
- TCK-20261207-PERSONALITY-BIAS-KEYS-NAME-GOAL-KINDS-THAT-DO-NOT-EXIST (D-a)
- TCK-20261207-A-DETOUR-THAT-ENDS-RESUMES-THE-FIRST-SUSPENDED-PROJECT-NOT-THE-ONE-IT-INTERRUPTED (D-b)
- TCK-20261207-COMMITTED-INTENTION-HAS-A-READER-BUT-NO-PRODUCER-AND-NEVER-COMPLETES (D-c)
- TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-CHECKS-ITS-OWN-CLASS-NAME-AS-AN-ATTRIBUTE (D-f)
- TCK-20261207-GENETICS-IS-COMPUTED-BUT-NEVER-APPLIED-AND-ATTRIBUTE-BIAS-IS-UNREAD (D-g)
- TCK-20261207-TURNING-POINT-WRITERS-HAVE-NO-CALLER-AND-THE-CONTRACT-BETRAYAL-BRANCH-IS-UNREACHABLE (D-h)
- TCK-20261207-THE-LEVEL-TO-NUMBER-SCALE-IS-COPIED-TWICE-AND-ONE-COPY-LACKS-MEDIUM-LOW (D-j)
- TCK-20261207-THE-SIMQ-FLAG-OVERRIDE-SILENTLY-IGNORES-OFF-AND-THE-FLAG-DEFAULT-COMMENT-IS-STALE
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/plans/systemic_world/roadmap.md §12.3
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md
- /mnt/data2/rpg-measure/cognition_part_a/architecture_review_cognition_design_v5.md

## Related Code Areas
- src/platform/rng.py (read)
- every rng caller
- src/domains/combat_engagement/power.py
- src/world/motivation/pressure_resolver.py

## Assumptions / Open Questions
- Line numbers in the design are on origin/main 40f51a393: re-check them at plan time.
- Its own plan.md before code. Pushes and evidence follow today's rules (#1093 8024911069, 8055495132), not the S9/S10 steps named in older text.
- **No off switch** (owner #1093 8024911069, 2026-12-24): this ships without a default-OFF flag. A broken step is fixed forward or reverted in git. This replaces design section 15.6 and every flag line in this ticket's earlier text.
- Test pins are rpg-planner's decision (#1045 7580614369); loosening a gate is an owner ask through the lead. Any ceiling raise names its retiring ticket.
- Bible chapter, parity ledger ids and divergence entry in the same change (design §15.7).
- Checkpoint and canonical rules from design §15.2. Determinism and sub-ids from design §15.1.

## Durable state, lifecycle and clocks
No new state. The registry is code constants plus tests.

## Problem
Sub-ids are bare literals, so one of them already collides.

## Approach
A registry, the tests and the hash-neutral cleanups.

## Revert Path
git revert.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
