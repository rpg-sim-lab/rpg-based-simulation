---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-AN-INTRUDER-LABEL-IS-READ-AS-A-FIGHT-ALREADY-ON
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-AN-INTRUDER-LABEL-IS-READ-AS-A-FIGHT-ALREADY-ON

## Title
An intruder that only stands there is counted as a danger
## Status
DONE
## Tier
hotfix
## Type
bug
## Priority
P2
## Route
R2
## Estimate
files 6; src small; layers 2
## Request Summary
The sites that only notice a danger ask hostility as if a fight were on, so a body whose only label is "intruder" counts as a danger anywhere, while the attack law refuses the blow (rpg-planner, 2026-12-26).
## Scope
- One shared context for the noticing sites: an intruder label counts only in a real fight.
## Out of Scope
- Detecting trespass. Contextual threat rows. Lead confirmation and partner choice.
## Acceptance Criteria
1. An idle intruder is on neither hostile list, adds no panic and holds no survival lock; one that closes in or struck does.
2. A threat row counts as before. The pinned verdict sites are unchanged.
## Related Tickets
- TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS (that half follows later; paused)
- overlap scan: 1 hit, none duplicate (TCK-20261223-ANIMALS-ARE-A-POPULATED-FACTION..., about `wild_fauna` relation rows)
## Related Docs
- `docs/mechanics/04_strategic_cognition.md`; divergence 2.293
## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261226-AN-INTRUDER-LABEL-IS-READ-AS-A-FIGHT-ALREADY-ON/` (plan, test plan)
## Related Code Areas
- `src/engine/body_verdicts.py`
## Assumptions / Open Questions
None.
## Durable state, lifecycle and clocks
None.
## Problem
A wolf with little hp keeps away from, or lets its food wait for, a townsperson who only stands there (on main the noticing sites ask as if fighting, e.g. `src/engine/tactical_threat.py:34`).
## Approach
`noticing_context` leaves `intruding` False unless the pair is engaged; the sites keep their own verdict call.
## Revert Path
Revert the commit.
## Implementation Notes
- `evaluate_emotional_state` and `filter_saliency` take a required keyword `tick`: a caller without it fails loudly. All callers in `src/` and `tools/` were searched: `perceived_neighbours`, `domain/cognition.py`, and `apply_routine_biasing` (which has no caller itself); none in `tools/`.
## Test Summary
- `tests/unit/engine/test_an_intruder_label_is_no_fight.py`: 11 passed on b0307b0a2.
- `tests/mechanic_scenarios/test_an_idle_intruder_is_no_danger.py`: 6 passed on cdb93240b (same `src/`); the four idle rows fail on main.
- On cdb93240b: architecture 406, strategic unit 1211, touched unit files 88, named integration files 26 (1 xfailed), mypy gate 0, import contracts and code health OK.
- Earlier full runs (f3eebe003): unit 14856 passed, mechanic scenarios 604 passed and 4 xfailed; every red was then fixed or rerun except the time-limit case in `test_core_rpg_report.py`, which passed in the later touched-files run.
- Known gap: the full integration set was not finished before merge (stopped at the kit's time limit near 95%, no failure shown); CI runs it.

## Files Changed
- `src/engine/body_verdicts.py` (`noticing_context`), `src/ai/goals/perceived_view.py`, and the six noticing sites
- `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md` (2.293)
- Tests: the two new files above and the stubs and rows that follow the new keyword

## Completion Summary
An intruder that only stands there is no longer counted as a danger by the sites that notice one; in a real fight it still counts. Trespass detection is not part of this and is paused.
