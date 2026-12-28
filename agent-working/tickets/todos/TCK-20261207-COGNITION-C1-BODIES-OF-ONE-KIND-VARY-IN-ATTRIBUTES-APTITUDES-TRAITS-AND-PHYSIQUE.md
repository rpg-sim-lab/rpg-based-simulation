---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE

## Title
Cognition C1: bodies of one kind vary in attributes, aptitudes, three new traits and a visible physique band

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
**Order in force since 2026-12-25** (owner #1093 8062534127, section A of `docs/plans/systemic_world/cognition_milestone_design.md`; it wins over the text below): slice 9, after C4.

Slice C1 (design §6, §15.1, §15.2, §15.9). Built jointly with W2 (TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES). Owner Q5.1 (curiosity, drive, loyalty) and Q5.2 (spreads per kind) were answered yes.

Authority: owner placement and design answers on #1045: 7471392508 (cognition after M1, the designer drafts), 7471998475, 7472032053 and 7472081222. Design: docs/plans/systemic_world/cognition_milestone_design.md (v8; section A is new). Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202. Filed by rpg-planner on 2026-12-07. **Not dispatched until M1 ends**, except where rpg-planner pulls a C0 defect forward.

**Narrowed on 2026-12-28** (#1093 8142743587): scope 1 and 2 are replaced by TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND and TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR. What stays here: curiosity, drive and loyalty (with the first ambition that reads them), physique_band, and a reader for `attribute_bias` or its removal. It closes when those two are merged and the rest has a home.

## Scope
1. A mean and spread per attribute and aptitude, per kind in data, rolled at build.
2. Genetics applied at birth, and `attribute_bias` given a reader or removed (from the closed genetics ticket).
3. The traits curiosity, drive and loyalty, with readers stubbed off.
4. physique_band set at build (design §15.9).

## Out of Scope
- Readers of the new traits (C3-C5).

## Acceptance Criteria
- A2's within-kind divergence rises above the baseline on the gate worlds.
- **This moves every compiled world, gate baseline and pinned hash when ON. The baseline-move batch goes to the owner when the slice is built** (lead, #1045 7472081222).
- Old checkpoints restore, with the new fields filled None.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261207-COGNITION-C0-DEFECTS-AND-CLEANUP-WITH-ONE-RNG-SUB-ID-REGISTRY (the sub-id registry first)

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/plans/systemic_world/roadmap.md §12.3
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md
- /mnt/data2/rpg-measure/cognition_part_a/architecture_review_cognition_design_v5.md

## Related Code Areas
- src/core/builder.py, src/systems/lifecycle_systems/genetics.py, src/content_semantics/personality.py, src/worldbuilding/compiler.py, data/content/living/

## Assumptions / Open Questions
- Line numbers in the design are on origin/main 40f51a393: re-check them at plan time.
- Its own plan.md before code. Pushes and evidence follow today's rules (#1093 8024911069, 8055495132), not the S9/S10 steps named in older text.
- **No off switch** (owner #1093 8024911069, 2026-12-24): this ships without a default-OFF flag. A broken step is fixed forward or reverted in git. This replaces design section 15.6 and every flag line in this ticket's earlier text.
- Test pins are rpg-planner's decision (#1045 7580614369); loosening a gate is an owner ask through the lead. Any ceiling raise names its retiring ticket.
- Bible chapter, parity ledger ids and divergence entry in the same change (design §15.7).
- Checkpoint and canonical rules from design §15.2. Determinism and sub-ids from design §15.1.

## Durable state, lifecycle and clocks
New trait and physique fields, appended last, with FieldRule fill None (design §15.2).

## Problem
Same-kind bodies are near-clones.

## Approach
Data spreads.

## Revert Path
Revert the PR.

## Implementation Notes
**2026-12-28, rpg-planner:** talent (part 5a) and birth traits (5b) of character_building_design.md replace the attribute, aptitude and inheritance scope here. This ticket closes when those two tickets are filed. Not covered by the design: the curiosity, drive and loyalty traits, `physique_band`, `attribute_bias` (no reader).

## Test Summary

## Files Changed

## Completion Summary

## Carried From Closed Tickets
- Carries TCK-20261207-GENETICS-IS-COMPUTED-BUT-NEVER-APPLIED-AND-ATTRIBUTE-BIAS-IS-UNREAD: apply genetics at birth, give `attribute_bias` a reader or remove it, record the ruling on each dead path and link the W2 ticket.
