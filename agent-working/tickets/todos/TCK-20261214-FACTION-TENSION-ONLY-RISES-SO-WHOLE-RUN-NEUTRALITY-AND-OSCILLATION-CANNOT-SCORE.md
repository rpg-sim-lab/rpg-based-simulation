---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-FACTION-TENSION-ONLY-RISES-SO-WHOLE-RUN-NEUTRALITY-AND-OSCILLATION-CANNOT-SCORE
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-FACTION-TENSION-ONLY-RISES-SO-WHOLE-RUN-NEUTRALITY-AND-OSCILLATION-CANNOT-SCORE

## Title
Faction ambient tension only rises, and scorers have no end-of-run hook, so the FACTION rules all_factions_neutral and tension_oscillation cannot score: design both

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 5; src 60-200; layers 2

## Request Summary
From lane A's FACTION dead-rules read (2026-12-14, branch rpg-faction-no-score-behaviour). The fix there makes only tension_active live (threshold_crossed on a crossing of the DEFEND_BORDER tension line). Two rules stay dead:
- all_factions_neutral (-25, "for the entire run"): a payload flag on one tension event can't know a whole-run fact. It needs a tick gate like diplomacy_dormant, evaluated on an event that arrives anyway, or an end-of-run evaluation hook, which scorers don't have.
- tension_oscillation: ambient faction tension only rises (+0.1 per RESOURCE_DEPLETED) and never falls in today's code, so nothing can oscillate.
Lane A's q11 re-measure (#1128 review 7691387107; all 81 SimQ keys at offset 0) found no corpus faction ever crosses tension 0.5, so DEFEND_BORDER (faction_decision.py:145) may never fire in the corpus either. Check this first, with tension levels per faction at end of run.
The second is a world gap as much as a scoring one: tension with no relief makes faction life one-way (owner 12-10: judge by fun, diversity, unpredictability).

## Scope
1. World side, a design proposal for the owner via the lead: what lowers ambient tension (time decay, resource recovery, diplomacy, trade), with values in data files.
2. Scoring side: an end-of-run evaluation path for whole-run rules, or a tick gate, chosen with the owner. Then make all_factions_neutral and tension_oscillation score.
3. Tests at the boundaries, and a SimQ re-measure of the FACTION keys.

## Out of Scope
- tension_active (fixed on lane A's branch).
- Pairwise faction thresholds (0.4/0.7) and diplomacy events.

## Acceptance Criteria
- An owner ruling on how tension falls and how whole-run rules are evaluated, cited.
- Both rules score in a test that reproduces their condition.
- The PR names its SimQ coverage (re-measured FACTION keys).

## Related Tickets
- TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
- TCK-20260806-SIMQ-FACTION-LIFECYCLE-TRAJECTORY

## Related Docs
- docs/simulation_quality/
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
- None yet.

## Related Code Areas
- src/simulation_quality/ (FactionScorer)
- FactionShaper and the faction tension update path

## Assumptions / Open Questions
- Whether tension relief is wanted at all is an owner design call.

## Durable state, lifecycle and clocks
Tension already lives in faction state; any decay rule needs its clock defined (per tick or per day) and its values in data.

## Problem
Two FACTION rules can never fire: one needs a whole-run view, the other needs tension that can fall.

## Approach
Design with the owner first, then implement both with tests and a re-measure.

## Revert Path
One commit each for the world rule and the scoring hook.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Ruling 2026-12-25
Tension calms slowly, rate in data, no diplomacy. First step reads the levels at the end of a run. Late. (rpg-designer, shown to the owner without objection, #1093 8067514804.)
