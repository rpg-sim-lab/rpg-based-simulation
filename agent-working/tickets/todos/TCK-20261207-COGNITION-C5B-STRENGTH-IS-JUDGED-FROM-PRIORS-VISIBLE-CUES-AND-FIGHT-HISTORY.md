---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C5B-STRENGTH-IS-JUDGED-FROM-PRIORS-VISIBLE-CUES-AND-FIGHT-HISTORY
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-COGNITION-C5B-STRENGTH-IS-JUDGED-FROM-PRIORS-VISIBLE-CUES-AND-FIGHT-HISTORY

## Title
Cognition C5b: strength is judged from kind priors, visible cues and fight history, combined by their certainty

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
**Order in force since 2026-12-25** (owner #1093 8062534127, section A of `docs/plans/systemic_world/cognition_milestone_design.md`; it wins over the text below): slice 9, last; needs C1 and C4. Whether three layers are needed is asked again then.

Slice C5b (design §5, §15.9). Owner Q4.1: a layered foundation from weak to strong. It also closes the KNOW-02 gap that today's apparent_power reads true stats (left to C5 by the owner, #1045 7472081222). The seam routing stays with TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM.

Authority: owner placement and design answers on #1045: 7471392508 (cognition after M1, the designer drafts), 7471998475, 7472032053 and 7472081222. Design: docs/plans/systemic_world/cognition_milestone_design.md (v8; section A is new). Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202. Filed by rpg-planner on 2026-12-07. **Not dispatched until M1 ends**, except where rpg-planner pulls a C0 defect forward.

## Scope
1. A three-layer judge_power on one power scale, with uncertainty floors in data.
2. Layer (b) reads the visible physique_band, size, gear and condition, never true stats.

## Out of Scope
- Disguise (later).

## Acceptance Criteria
- Measure M12 (judgement error per layer and combined) is pre-registered and reported on the gate worlds, not tuned to pass. It folds in TCK-20260915's 3x mismatch read.
- The apparent_power change has its own before/after.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE (physique_band)
- TCK-20261207-COGNITION-C4-BODIES-HOLD-TYPED-BELIEFS-ABOUT-OTHER-BODIES-AND-TELL-THEM (BodyBelief)
- TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/plans/systemic_world/roadmap.md §12.3
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md
- /mnt/data2/rpg-measure/cognition_part_a/architecture_review_cognition_design_v5.md

## Related Code Areas
- src/domains/combat_engagement/power.py, the judge_power seam

## Assumptions / Open Questions
- Line numbers in the design are on origin/main 40f51a393: re-check them at plan time.
- Its own plan.md before code. Pushes and evidence follow today's rules (#1093 8024911069, 8055495132), not the S9/S10 steps named in older text.
- **No off switch** (owner #1093 8024911069, 2026-12-24): this ships without a default-OFF flag. A broken step is fixed forward or reverted in git. This replaces design section 15.6 and every flag line in this ticket's earlier text.
- Test pins are rpg-planner's decision (#1045 7580614369); loosening a gate is an owner ask through the lead. Any ceiling raise names its retiring ticket.
- Bible chapter, parity ledger ids and divergence entry in the same change (design §15.7).
- Checkpoint and canonical rules from design §15.2. Determinism and sub-ids from design §15.1.

## Durable state, lifecycle and clocks
None new beyond the BodyBelief band cache.

## Problem
Bodies judge opponents from true stats.

## Approach
Layered estimate.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
