---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C3-BODIES-HOLD-AMBITIONS-AS-VECTORS-SCALED-BY-ABSTRACTION
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-COGNITION-C3-BODIES-HOLD-AMBITIONS-AS-VECTORS-SCALED-BY-ABSTRACTION

## Title
Cognition C3: bodies hold up to four ambitions as vectors over drive axes, with abstraction scaled by an intelligence property

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
**Order in force since 2026-12-25** (owner #1093 8062534127, section A of `docs/plans/systemic_world/cognition_milestone_design.md`; it wins over the text below): after the thin loop, as the FULL version: several ambitions at once in order of priority, vectors, and the rest of the catalogue. The first version, one ambition at a time, is TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME.

Slice C3 (design §2, §15.1). Owner Q1.1 (abstraction scales with intelligence), Q1.2 (vectors) and the 12 types (7472081222) were answered.

Authority: owner placement and design answers on #1045: 7471392508 (cognition after M1, the designer drafts), 7471998475, 7472032053 and 7472081222. Design: docs/plans/systemic_world/cognition_milestone_design.md (v8; section A is new). Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202. Filed by rpg-planner on 2026-12-07. **Not dispatched until M1 ends**, except where rpg-planner pulls a C0 defect forward.

## Scope
1. The Ambition model, catalogue and drive-axis mapping in data, including the new drive keys strength, mastery and standing (lead direction).
2. The eligibility rule: min_band or kind-natural; hunt requires meat; kin requires reproduction or a group.
3. Draws on the AMBITION_DRAW block.
4. This replaces C2's stub A.

## Out of Scope
- Telling (C4), the revision table (C5a).

## Acceptance Criteria
- Measures M1 (ambition share), M4, M5, M10 and M11 are read against the baseline.
- The low-abstraction kinds hold only concrete ambitions, with a test.
- No kind name appears in code.
- In a gate world, a body holding a guild lead with an active mastery plan makes at least one region walk and one look (the S3 region walk, owner decision #1093 7791882043). S3 lands with 0 walks and 0 looks in every gate world (q74 AREA spy), so this is its first real trigger (added by rpg-planner 2026-12-17; the C2 material-need line feeds it).

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/plans/systemic_world/roadmap.md §12.3
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md
- /mnt/data2/rpg-measure/cognition_part_a/architecture_review_cognition_design_v5.md

## Related Code Areas
- src/core/strategic.py, data/content/living/drive_profiles.yaml, cognition_profiles.yaml

## Assumptions / Open Questions
- Line numbers in the design are on origin/main 40f51a393: re-check them at plan time.
- Its own plan.md before code. Pushes and evidence follow today's rules (#1093 8024911069, 8055495132), not the S9/S10 steps named in older text.
- **No off switch** (owner #1093 8024911069, 2026-12-24): this ships without a default-OFF flag. A broken step is fixed forward or reverted in git. This replaces design section 15.6 and every flag line in this ticket's earlier text.
- Test pins are rpg-planner's decision (#1045 7580614369); loosening a gate is an owner ask through the lead. Any ceiling raise names its retiring ticket.
- Bible chapter, parity ledger ids and divergence entry in the same change (design §15.7).
- Checkpoint and canonical rules from design §15.2. Determinism and sub-ids from design §15.1.

## Durable state, lifecycle and clocks
Ambition records (design §12).

## Problem
Creatures have no lasting goal.

## Approach
Vector ambitions.

## Revert Path
Revert the PR.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P3.** The full form of ambitions; the first form is TCK-20261225-A-BODY-HOLDS-ONE-AMBITION.

## Test Summary

## Files Changed

## Completion Summary
