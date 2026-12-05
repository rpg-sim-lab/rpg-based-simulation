---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK
phase: open
date: 2026-11-17
tags: []
---

# TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK

## Title
The SimQ COGNITION scorer counts decision_divergence_detected once per tick, so one stale cause reads as an S or A grade

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found by lane D's Read A: event_shapers.py:913-935 emits decision_divergence_detected on every tick where the top concern is a DANGER above 0.7 while the current project is non-survival, and the COGNITION scorer adds +5 per event. One stale concern held for about 100 ticks produced an S/A grade on simq_routing_test s42 (500t and 1000t), from no data. That grade can anchor nothing until this is fixed (rpg-designer).

Filed by rpg-planner during M1 Phase 1 (owner #715 6936893143: deeper issues found now are filed and fixed in Phase 3 unless they are hard errors). rpg-designer ruled the class.

## Scope
1. Count the divergence per episode (one cause, one run of ticks) or rate-normalise it.
2. Re-read the affected corpus anchors.
3. (Added 2026-12-05, owner #1045 7436251301 item 3; rpg-designer ruling, inspected at 183db2e9c.) Make the emitter and the scorer agree on one meaning. The emitter fires when a body acts against its own top danger (a non-survival project under a DANGER concern above 0.7); CognitionScorer scores it as positive subjective_divergence ("entities in same region diverged on route choice"). Either score it as a warning tag or rename and re-score it so both mean the same thing. Gate it per episode, as decision_diverged_by_belief already does with DivergenceEpisodes.started.
4. Note: CognitionScorer.score is called twice per event. The grade is counted once, so it is unaffected, but the scorer holds state (_omniscience_fired, the dormant flag); check that the double call has no effect there.

## Out of Scope
- Any change in Phase 1 unless it is found to be a hard error.
- The behaviour half: loop_detected while a body keeps a non-survival project under high danger is a behaviour question for the held cognition rework, not this scorer ticket (owner 7436251301).

## Acceptance Criteria
- A sustained single-cause divergence counts once per episode, or is normalised, with a test.
- The simq_routing COGNITION anchors are re-read under the fix.
- Emitter and scorer agree on the event's meaning, with a test that a body acting against its top danger is not scored as positive divergence.
- The known-red entries this ticket owns (simq_routing_test s42 500t and 1000t COGNITION, urban_political s123 500t COGNITION; owner 7436251301) are removed once the re-run and re-anchor land.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- as named in the Request Summary

## Assumptions / Open Questions
- 2026-12-05: ownership moves to rpg-planner-ubuntu (owner #1045 7438036341; brief #1045 7438053644). urban_political s123 500t COGNITION has the same gained-data cause with a different regression window (from 11-30, #1024..#1035); it is covered by owner 7436251301 item 3 and goes under this ticket. The unowned-red tickets TCK-20261202-SLOW-SIMQ-ROUTING-SEED42-500T-/1000T-COGNITION-GRADE-UNOWNED and TCK-20261202-SLOW-URBAN-POLITICAL-SEED123-500T-COGNITION-GRADE-UNOWNED are cited here only; ubuntu testing-planner closes them (and the unit_selfmodel one) after the u24 known-reds PR merges (ubuntu lead, 2026-12-05).
- Known-red entries (testing-planner, checked against main 19043cc2b, 2026-12-05): no shadowing. UP123's EXIT-CODE-2 entry matches only its 1000t social_economy id, and the three COGNITION ids resolve to nothing today. Two pins assert that simq_routing_test s42 COGNITION stays unowned (the 11-23 no-owner pin and test_real_file_owns_the_one_corpus_test_that_reads_a_held_row_by_its_exact_id). Exempting them is a separate owner ask, which testing-planner sends via the lead.
- Line numbers are from the M1 Phase 1 branches on 2026-11-17; re-check before acting.

## Implementation Notes
- Binding M1 rule: species reads via species_of(), label reads via occupation_of(); never read `kind`.

## Test Summary

## Files Changed

## Completion Summary
