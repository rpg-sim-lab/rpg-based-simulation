---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM
phase: done
date: 2026-12-17
tags: [combat, cognition, content]
---

# TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM

## Title
Power bands in data and the `judge_power` seam (M1 item 2, PR1)

## Status
DONE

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
- [x] Cuts and step live in data, validated, with no code default.
- [x] Every placed kind declares its bands.
- [x] A level-1 band mismatch is a list (one-time script), not a failure.
- [x] `judge_power` follows the spec and the designer rulings; a tie is no.
- [x] The seam writes nothing, has no caller and moves no state hash.

## Related Tickets
- TCK-20261109-M1-COARSE-PROPERTY-BANDS-AND-THE-APPRAISAL

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (item 2)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261217-M1-POWER-BANDS-IN-DATA-AND-THE-JUDGE-POWER-SEAM/

## Related Code Areas
src/content/, src/engine/, src/domains/combat_engagement/

## Assumptions / Open Questions
- PR body limit (Q4): OBSERVED = perceived now with an OpponentModel entry at any tick; a typed first-seen record is C5b's.
- Company uses `faction_hostile`, which depends on engagement and distance: for a contextual threat or intruder pair the other body reads hostile once engaged while its idle pack does not, so the company bonus can vanish in the fight and `can_overcome` can change when a target is picked. Decide in PR2 plan.
- `perceived_neighbours` includes a body that recently hit the observer even when the sense gate fails; `judge_power` uses `perceives` only, so that attacker is judged unseen and a felt-hit companion is not counted. Decide in PR2 plan.
- A FLED outcome alone gives the FOUGHT basis, so the true band is read while the other is unperceived (the plan includes FLED). Decide in PR2 plan.
- `perceived=` is not checked: callers must pass an uncapped perceived list. Decide in PR2 plan.
- Designer rulings D1-D3 on the first three are recorded in plan.md ("PR2 open decisions").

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
- Band list (q108, band_list_kit_v2.sh, head c5b1b1f66): `/mnt/data2/rpg-measure/power-bands/out_band_list_v2/band_list.out` sha256 73ebf6df8ec331a9e3f5e8a778e23b2500af6ea1bb95c61b7ce8837630688586 (json 734635c9acee1c47e4e97006030d78c52d49467d8952c5e7b5e44675daa3b672). `compiles=35 bodies=1870 level1_groups=35 mismatch_groups_gate=3 mismatch_groups_other=3 absent_species=4`. Mismatches (gate and other alike): goblin leader 40.0 is large (declared small); human blacksmith 14.5 and merchant 12.5 are small (declared medium). No compiled body: dragonkin, dwarf, slime, troll.
- Cuts [16.0, 32.0, 64.0] are final; the 3 mismatches are kept (designer ruling, `.claude/handover/drafts/rpg-designer-item2-final-band-cuts.md`, sha256 5a40b4381e691667749e403cc042f7679d8bbf01b777f5d2344d3f49e3995987).
- PR kit (q109, head c5b1b1f66 vs ca6a3f470, `/mnt/data2/rpg-measure/power-bands/out_v1`): t0 state and canonical hashes equal 9/9, catalogue fingerprint moved 9/9; 7200-tick final hash equal 3/3; hunger rows and predation by kind pair equal; SimQ moved cells 0; @slow 105 passed, 2 failed (also at base), 47 skipped, 2 xfail, 1 xpass; mypy new 0; import contracts 17 kept. Two reds at head only: the perception guard (P1) on a `len(state.entities)` no-cap argument (replaced by `sys.maxsize`) and the mechanism-registry pins (5 new src files: scope 426 to 431, unbound 280 to 283).
- PR2 plan note (rpg-planner ruling): PR2, which adds the callers, binds `src/engine/power_judgement.py::judge_power` under `combat_engagement`; PR1 leaves it unbound because nothing calls it.

## Files Changed
- src/content/: power_settings.py (new), schema.py, repository.py, matrix.py, validator.py
- src/engine/: power_judgement.py, body_verdicts.py, observed_acts.py, region_trauma.py (new); old homes import the moved names back
- src/domains/combat_engagement/: memory_store.py, phase.py (`opponent_subject_key` moved)
- data/content/strategy/power_settings.yaml (new), data/content/living/species.yaml
- docs/: register D-14, content usage matrix row, step-0 citation updates; registries/mechanisms.yaml (3 repointed citations)
- tests/unit/: 3 new seam test files, leaf-import guard, patch targets that followed the moved code

## Completion Summary
Power-band cuts and kind fields are in data and `judge_power` judges one body against another, with no caller yet; step 0 moved the verdict functions into leaf modules so the seam can import them. Behaviour is unchanged (q109: state and canonical hashes equal, SimQ moved cells 0). PR2 adds the callers and decides the open points above.
