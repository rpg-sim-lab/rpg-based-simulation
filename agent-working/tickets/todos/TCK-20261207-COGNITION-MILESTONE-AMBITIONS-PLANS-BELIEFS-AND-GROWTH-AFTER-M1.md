---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1

## Title
Cognition milestone after M1: ambitions as vectors, plan chains with guaranteed resume, typed beliefs about bodies, and a growth loop

## Status
EPIC_SCOPED

## Tier
epic

## Type
feature

## Priority
P1

## Request Summary
The milestone between M1 and M2 (roadmap §12.3). The owner reviewed three lives and found creatures poor in goals: no higher goal, only roaming and survival (#1045 7471390157). The owner answered every design question.

Authority: owner placement and design answers on #1045: 7471392508 (cognition after M1, the designer drafts), 7471998475, 7472032053 and 7472081222. Design: docs/plans/systemic_world/cognition_milestone_design.md (v7, sha256 f850b94b...cca6b). Spec review: 7472119320. Architecture review: 7472263969, re-checks 7472352771 and 7472411202. Filed by rpg-planner on 2026-12-07. **Not dispatched until M1 ends**, except where rpg-planner pulls a C0 defect forward.

## Scope
Children in build order (design §9), each with its own plan:
- FIRST (owner direction 2026-12-09, #1045 7539452891): TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS. It folds in W1's flag verdicts and topic B6, and runs before C0. Decided #1093 8026826158 and closed; its cuts are TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR and TCK-20261224-COGNITION-CUTS-THAT-LEAVE-THE-STATE-HASH-ALONE, before or after the scored brain's first PR, never mixed with it.
- C0: TCK-20261207-COGNITION-C0-DEFECTS-AND-CLEANUP-WITH-ONE-RNG-SUB-ID-REGISTRY
- C1: TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE
- C2: TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP
- C3: TCK-20261207-COGNITION-C3-BODIES-HOLD-AMBITIONS-AS-VECTORS-SCALED-BY-ABSTRACTION
- C4: TCK-20261207-COGNITION-C4-BODIES-HOLD-TYPED-BELIEFS-ABOUT-OTHER-BODIES-AND-TELL-THEM
- C5a: TCK-20261207-COGNITION-C5A-TURNING-POINTS-RESHAPE-THE-SELF-MODEL-AND-AMBITIONS
- C5b: TCK-20261207-COGNITION-C5B-STRENGTH-IS-JUDGED-FROM-PRIORS-VISIBLE-CUES-AND-FIGHT-HISTORY
- Quest pursuit (ambition layer, placed here by owner 7505422615): TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD. Design: rpg-designer draft sha a374c283; its Q1-Q3 are held until this milestone.
- C6: TCK-20261207-ONE-FULL-FEATURED-REVIEW-WORLD-PROFILE. The W1 verdicts (TCK-20261207-EACH-OFF-FEATURE-FLAG-GETS-A-VERDICT-ON-RETIRE-REWORK-OR-SWITCH-ON) moved to the FIRST item (owner 2026-12-09).
- Design item beside B1-B7 (owner direction 2026-12-09, #1045 7548260204, timing 7548291017): TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA. Every action comes from the brain as a scored, traceable decision with per-kind data. Its M1 inventory, TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED, comes first. Its place in the build order is set when the design is approved.
- Related, same owner direction: TCK-20261209-NO-STRING-LITERAL-KIND-REACHES-A-PROJECT-GOAL-OR-DIRECTIVE-CONSTRUCTOR (typed kind boundaries; placed by rpg-planner).

## Out of Scope
- Part A measurement (A1-A5), which runs during M1 under its own tickets.
- Lies and rumour-with-motive (owner Q3.2).

## Acceptance Criteria
- Every child closes with its works/doesn't signal.
- The B7 measures (design §8) are reported against the A2 baseline, with targets pre-registered before the first slice run.

## Related Tickets
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1 (the sibling track)
- TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE (the A2 baseline)

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/plans/systemic_world/roadmap.md §12.3
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md
- /mnt/data2/rpg-measure/cognition_part_a/architecture_review_cognition_design_v5.md

## Related Code Areas
- src/core/strategic.py, src/core/cognition.py, src/systems/strategic_systems/, data/content/living/

## Assumptions / Open Questions
- Line numbers in the design are on origin/main 40f51a393: re-check them at plan time.
- Its own plan.md before code (design review 22). Every run under an S9, and every push under an S10.
- **No off switch** (owner #1093 8024911069, 2026-12-24): every slice ships without a default-OFF flag. A broken step is fixed forward or reverted in git. This replaces design section 15.6.
- Any test-expectation, pin or value change is an owner ask. Any ceiling raise names its retiring ticket.
- Bible chapter, parity ledger ids and divergence entry in the same change (design §15.7).
- Checkpoint and canonical rules from design §15.2. Determinism and sub-ids from design §15.1.

## Durable state, lifecycle and clocks
Per child.

## Problem
Creatures have no lasting goals, no plan longer than 3 steps, no beliefs about others and no growth loop.

## Approach
Seven slices, with no off switches.

## Revert Path
Per child: revert its PR.

## Implementation Notes
- 2026-12-12 (lane B, read): SimQ INFORMATION rewards `decision_diverged_by_belief` at weight 30, about 96% of that pillar's positive volume on the 55f37f799 runs. The event means one body holds a vague or exhausted lead while on a project that is not about information. Decide in this milestone whether that deserves a reward, and what good use of information should score instead.

## Test Summary

## Files Changed

## Completion Summary
