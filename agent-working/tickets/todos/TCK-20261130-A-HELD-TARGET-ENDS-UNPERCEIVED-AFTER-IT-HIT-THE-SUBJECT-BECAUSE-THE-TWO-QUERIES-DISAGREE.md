---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261130-A-HELD-TARGET-ENDS-UNPERCEIVED-AFTER-IT-HIT-THE-SUBJECT-BECAUSE-THE-TWO-QUERIES-DISAGREE
phase: open
date: 2026-11-30
tags: [cognition]
---

# TCK-20261130-A-HELD-TARGET-ENDS-UNPERCEIVED-AFTER-IT-HIT-THE-SUBJECT-BECAUSE-THE-TWO-QUERIES-DISAGREE

## Title
A held target can end as unperceived right after it hit the subject, because perceived_neighbours admits a felt hitter and held_target_perceived doesn't

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30. Post-M1, HELD for the cognition plan (rpg-designer, drafts/rpg-designer-fc1-ownjob-read.md fc0a6105, FC-2; EXECUTED one row). Not FC-1's: it's PERC-02b's (3b), with 0 rows in the earlier stage 1.

One row, crowded_frontier seed 42, 5000 t, FIX 42aafc81c (S9 #715 7275336663): project proj_combat_engage_435, subject 5, target 25, tick 475: the held target ended with the target unperceived and having hit subject 5 within 10 t. No re-adoption, no repeat (the limit is 5 or more in 100 t). The other two worlds 0.

Cause (designer, inspected): `perceived_neighbours` admits a felt hitter (a hit within the window); `held_target_perceived` and `relation` don't.

Overlap scan: the todos (felt, unperceived, held target): none; TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (#1024) is the source.

## Scope
1. Decide the one rule for a body the subject felt hit from but can't perceive (the designer, with the cognition plan): does a held target survive, and for how long.
2. Make both queries follow it, with a test of the row's shape and the controls.

## Out of Scope
- FC-1's recency rule.

## Acceptance Criteria
- The rule is recorded; the test shape passes; the own-job FC-2 counter is re-read (0 or the ruled value).

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION, TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP

## Related Docs
- docs/mechanics/04_strategic_cognition.md (perception), docs/guidelines/intentional_divergences.md 2.211

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-fc1-ownjob-read.md (fc0a6105); perceived_decisions_stage0/out_stage1_fc1

## Related Code Areas
- src/engine/perceived_neighbours.py, src/ai/goals/perceived_view.py (held_target_perceived), src/engine/tactical_objective.py, src/systems/strategic_systems/entity_target_objective.py

## Assumptions / Open Questions
- HELD until the cognition plan.

## Durable state, lifecycle and clocks
- No new state expected.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
