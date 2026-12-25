---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C4-BODIES-HOLD-TYPED-BELIEFS-ABOUT-OTHER-BODIES-AND-TELL-THEM
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-COGNITION-C4-BODIES-HOLD-TYPED-BELIEFS-ABOUT-OTHER-BODIES-AND-TELL-THEM

## Title
Cognition C4: bodies hold typed beliefs about other bodies and opportunities, and tell them at existing interactions

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
**Order in force since 2026-12-25** (owner #1093 8062534127, section A of `docs/plans/systemic_world/cognition_milestone_design.md`; it wins over the text below): slice 9, first in it, BEFORE C1 and the full C3. It needs its own design review and an estimate before it starts. It also adds "told it is gone" as a failure reason.

Slice C4 (design §4, §15.8). Owner Q3.1 (telling only at existing interactions) was answered yes, and Q3.2 (no lies) holds. BodyBelief covers every kind equally.

Authority: owner placement and design answers on #1045: 7471392508 (cognition after M1, the designer drafts), 7471998475, 7472032053 and 7472081222. Design: docs/plans/systemic_world/cognition_milestone_design.md (v8; section A is new). Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202. Filed by rpg-planner on 2026-12-07. **Not dispatched until M1 ends**, except where rpg-planner pulls a C0 defect forward.

## Scope
1. BodyBelief as its own typed field.
2. Opportunity kinds through an extended LeadKind (design §15.2).
3. Telling in a belief_exchange phase, with certainty dropping one grade per hop.
4. Type the existing beliefs dict as Dict[str, BeliefEntry].
5. This replaces C2's stub resolvers.

## Out of Scope
- Lies and deception.

## Acceptance Criteria
- Measure M7 (belief reach) is read against the baseline.
- The leads golden hash moves only for the new lead kinds; the PR names the cause.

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
- src/core/strategic.py, the perception step, a new belief_exchange phase

## Assumptions / Open Questions
- Line numbers in the design are on origin/main 40f51a393: re-check them at plan time.
- Its own plan.md before code. Pushes and evidence follow today's rules (#1093 8024911069, 8055495132), not the S9/S10 steps named in older text.
- **No off switch** (owner #1093 8024911069, 2026-12-24): this ships without a default-OFF flag. A broken step is fixed forward or reverted in git. This replaces design section 15.6 and every flag line in this ticket's earlier text.
- Test pins are rpg-planner's decision (#1045 7580614369); loosening a gate is an owner ask through the lead. Any ceiling raise names its retiring ticket.
- Bible chapter, parity ledger ids and divergence entry in the same change (design §15.7).
- Checkpoint and canonical rules from design §15.2. Determinism and sub-ids from design §15.1.

## Durable state, lifecycle and clocks
BodyBelief and the extended leads (design §12, §15.2).

## Problem
Creatures know nothing about one another beyond grudges.

## Approach
Typed beliefs and telling.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
