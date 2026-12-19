---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM
phase: inprogress
date: 2026-12-17
tags: [combat, cognition, content]
---

# TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM

## Title
Power bands in data and the `judge_power` seam (M1 item 2, PR1)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 42; src 401+; layers 3

## Request Summary
M1 item 2 PR1: S0 (power-band cuts and kind fields in data) and S1 (the pure `judge_power` seam). No caller, no state-hash move. Child of TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL.

## Scope
Plan steps 1-7 and the designer rulings, in the staging plan.

## Out of Scope
Any caller of `judge_power` (PR2), KindExperience, new durable state, parity rows (PR2).

## Acceptance Criteria
- [ ] Cuts and step live in data, validated, with no code default.
- [ ] Every placed kind declares its bands.
- [ ] A level-1 band mismatch is a list (one-time script), not a failure.
- [ ] `judge_power` follows the spec and the designer rulings; a tie is no.
- [ ] The seam writes nothing, has no caller and moves no state hash.

## Related Tickets
- TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (item 2)

## Related Stored Artifacts
None.

## Related Code Areas
src/content/, src/engine/, src/domains/combat_engagement/

## Assumptions / Open Questions
- PR body limit (Q4): OBSERVED = perceived now with an OpponentModel entry at any tick; a typed first-seen record is C5b's.

## Durable state, lifecycle and clocks
None: `PowerJudgement` is not stored or serialised.

## Problem
"Can I win?" has no single judgement, and its band cuts and kind traits are not data. The verdict code it needs also forms an import cycle.

## Approach
Move the shared verdicts into leaf modules (move only, hash-proven), then add the cuts and kind fields as data and one pure `judge_power` read with no caller. Callers come in PR2.

## Revert Path
Revert the PR's merge commit. No durable state or save format changes; only the catalogue fingerprint moves back.

## Implementation Notes
- Step 0 (move only): pair verdicts, observed acts and the hazard trauma threshold moved into `engine/body_verdicts.py`, `engine/observed_acts.py` and `engine/region_trauma.py` to break an import cycle. Its own hash proof (q105, head 281e4cd2f against ca6a3f470): t0 state and canonical hashes equal 9/9 (3 gate worlds, seeds 42/123/456); 7200-tick seed-42 final hash equal 3/3.
- Seam: `engine/power_judgement.py`, the `power_settings` content family, the species `danger`/`speed`/`temperament`/`group_habit` fields. No caller.
- The level-1 band mismatch list is a one-time script over compiled bodies (not a validator rule; the earlier CAT-BAND-001 idea is dropped). Not yet run.
- PR2 (note N6): the bands are score factors, not a veto. PR2 needs a before/after cost read and must pass `state` to `can_overcome`, `appraise` and `present_threat_terms`.

## Test Summary
- q105 unit dirs at 281e4cd2f: 4730 passed, 6 failed. 2 were step-0 test references to the moved taboo cache (fixed, 74ecb3209); 4 came from the kit's OBS_MODE=OFF env (they pass at base and head without it).
- The 3 new seam test files: 62 passed, after 2 test fixture fixes (a state field that does not exist; a company fixture that used a wolf, which can eat the observer).
- Still owed: the PR kit (wider suites, `@slow`, mypy, lint-imports, code health, no-hash-move gate-world proof).

## Files Changed
- src/content/: power_settings.py (new), schema.py, repository.py, matrix.py, validator.py
- src/engine/: power_judgement.py, body_verdicts.py, observed_acts.py, region_trauma.py (new); old homes import the moved names back
- src/domains/combat_engagement/: memory_store.py, phase.py (`opponent_subject_key` moved)
- data/content/strategy/power_settings.yaml (new), data/content/living/species.yaml
- docs/: register D-14, content usage matrix row, step-0 citation updates; registries/mechanisms.yaml (3 repointed citations)
- tests/unit/: 3 new seam test files, leaf-import guard, patch targets that followed the moved code

## Completion Summary
Not complete: the band list script and the PR kit are still to run.
