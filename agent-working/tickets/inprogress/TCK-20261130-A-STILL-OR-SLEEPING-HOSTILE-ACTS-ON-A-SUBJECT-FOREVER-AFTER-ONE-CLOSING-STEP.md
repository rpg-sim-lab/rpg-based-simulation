---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP
phase: open
date: 2026-11-30
tags: [cognition, combat]
---

# TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP

## Title
A hostile that stepped closer once and then stands still or sleeps within 4 tiles keeps "acting on" the subject for as long as neither moves, so a pressing need can be held back, the wake is skipped and the pair counts as engaged

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30. HARD, M1 (rpg-designer, drafts/rpg-designer-3b-ownjob-stage1-read.md 42ba67f0; FC-1). Reproduced: EXECUTED, spied, FIX a6500f95e (stage 1, S9 #715 7271650718).

The own-job count on #1024 (PERC-02b): 216 episodes (crowded_frontier 92, frontier_living_world 124, urban_political 0; seed 42, 5000 t), four of them 100 ticks or longer: 321, 131, 211 and 141 t. List: /mnt/data2/rpg-measure/perceived_decisions_stage0/designer_followup/ and designer_followup_fc1_episodes.txt (e6a8b40f). Most are 1 t.

Cause (INSPECTED on a6500f95e by the designer and rpg-planner): `closed_the_distance` (src/engine/tactical_threat.py:109) reads only `last_position`, which is written by a step or a swap and not cleared when a body stands still. 3b put closing back through `hostile_acts_on` / `need_yields`, and `is_engaged` (hostility.py) and the THREATENING and TARGETED terms read `coming_for`, so a still or sleeping closer counts as acting.

Why it's HARD: it breaks a user-confirmed law, not a number. Memo row 88 (TCK-20261023-AN-ACTING-HOSTILE-IS-AN-ACT-NOT-A-STATE: closing is sticky, "no longer hold back an escalated need") and divergence 2.211's own line ("a hostile that stands still and has not struck is not acting"). It is NOT shown that a meal was lost: no starvation death in any cell and V3 = 0 in 15 of 15 cells.

Overlap scan: search_docs (last_position, closed the distance, hostile acts on) and the todos found TCK-20261023-AN-ACTING-HOSTILE-IS-AN-ACT-NOT-A-STATE (done; the law), and TCK-20261130-COMING-FOR-ME-READS-ONE-CLOSING-STEP-AS-INTENT (HELD; one real step by a passer-by). Neither covers a still or sleeping closer.

## Scope
1. The rule: closing is an act only while recent. `closed_the_distance(other, subject, tick)` is True only when today's test holds AND `other.navigation.last_moved_tick` is not None AND 0 <= tick - last_moved_tick <= W. W is a data value beside `engagement_hold_ticks` (`closing_recent_ticks: 10`, equal to the brain cadence and the hit window), load-validated >= 1 like its neighbour. One function covers coming_for, hostile_acts_on, need_yields, is_engaged, THREATENING and TARGETED.
2. **Before building:** list every live caller that passes no tick, to the designer through rpg-planner; none may lose a reading silently. With no tick, closing is not read (today: read unbounded).
3. Tests, each failing on main where it's the changed behaviour: (1) a hostile that closed and stood longer than W isn't acting, engaged, THREATENING or TARGETED; (2) exactly W and W + 1; (3) asleep after a close, not acting; (4) a live mover closing every step still acts; (5) a hit within its window still acts after the closing lapses; (6) last_moved_tick None; (7) the decision-32 wake returns for an adjacent still hostile.
4. Docs: ch04, divergence 2.211 (closing is bounded) and 2.89, the parity rows that cite coming_for or acting; a limits line for the yield displacement (it stamps last_moved_tick but not last_position; SKIPPABLE).

## Out of Scope
- `_is_closing` (AGENCY-07's CLOSING flight term): sticky before 3b, row 88 keeps it for flight; its stickiness is a note only.
- The one-step passer-by (TCK-20261130-COMING-FOR-ME-READS-ONE-CLOSING-STEP-AS-INTENT).

## Acceptance Criteria
- The tests above; the full gate (unit, integration, architecture, mechanic_scenarios, the checkpoint/digest tests by name); a moved gate pin goes to the designer first; a repin is an owner ask.
- The own job: the kit's FC-1 counter, unchanged (af253219's, or its successor with an approved sha), crowded_frontier and frontier_living_world s42 x 5000 t: rows = 0, H1 and the other bars as before, need_yields True > 0. Any W other than 10 needs the designer's new definition. It's its own S9.
- Expected effect, not a bar: holds lift beside a resting still hostile; the 2-tick wake returns beside a still hostile. Either can move a world's trajectory.

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (#1024, 3b), TCK-20261023-AN-ACTING-HOSTILE-IS-AN-ACT-NOT-A-STATE, TCK-20261130-COMING-FOR-ME-READS-ONE-CLOSING-STEP-AS-INTENT
- TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET (parked)

## Related Docs
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md 2.89, 2.211, docs/engine/contracts/tactical_contract.md

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-3b-ownjob-stage1-read.md (42ba67f0), rpg-designer-3b-ownjob-definition-merged.md (96f5edca)

## Related Code Areas
- src/engine/tactical_threat.py (closed_the_distance, coming_for, hostile_acts_on, need_yields), src/engine/hostility.py (is_engaged), src/engine/appraisal.py, src/engine/engagement_hold.py (the data value's neighbour), data/content/strategy/engagement_settings.yaml

## Assumptions / Open Questions
- Its place in M1 order is the owner's. 

## Durable state, lifecycle and clocks
- No new state; it reads `last_moved_tick`, which exists. A new data value (`closing_recent_ticks`) is part of the catalog fingerprint.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
