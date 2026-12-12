---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT
phase: done
date: 2026-12-12
tags: []
---

# TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT

## Title
A wounded starving body will not eat what it carries while an idle enemy is in sight

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 5; src 1; layers 1

## Problem
A wounded body counts every hostile in view as a present threat, so a starving one did not eat food it carried, or a carcass beside it, while an idle enemy stood anywhere in sight, and could die there (before this change: `src/engine/tactical_rest.py:96`, `eat_carried_update`, and `eat_at_corpse_in_place_update`).

## Approach
At or past the starving line the two in-place eating steps read `need_yields` (a hostile acting on the body) through one test, `meal_is_held_back`. Nothing else changes.

## Revert Path
Revert the PR's commit on `main`: `meal_is_held_back` goes and both steps read `in_danger` again. No stored state or data changes.

## Request Summary
Found 2026-12-12 on the branch of TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT (executed: a per-tick probe of the test `test_a_real_meal_is_counted_and_scores_in_survival` staging, frontier_living_world seed 42).
- `eat_carried_update` (`src/engine/tactical_rest.py`) returns nothing when `in_danger` holds; `in_danger` is any of `present_threat_terms`, and WOUNDED (health ratio under 0.7) holds for any hostile in view, at any distance, moving or not.
- The worker (hp 2, hunger 100) gathered berries with an idle hostile 12 tiles away in view, did not eat, did not leave (past the starving line only an acting hostile outranks the need) and was killed at tick 109. Without the hostile in view it ate at tick 40 and lived.
- The gate is main's behaviour (memo row 88, shape S1: eat and rest in place keep the full terms). Better night sight only let the body see the hostile.

## Scope
rpg-designer's choice (relayed by rpg-planner, 2026-12-12; the owner said yes, #1093 comment 7651230714):
- Only at hunger >= `STARVING_LINE` (95): eat-carried and eat-at-corpse yield to `need_yields` (a hostile ACTING on the body) instead of `in_danger` (any present-threat term).
- Its own small PR, merged before #1107, which then merges main.
- Failing-first test: a unit test of a wounded body past the line, holding food, with an idle hostile in view. The held test `test_a_real_meal_is_counted_and_scores_in_survival` (#1104) is the proof on #1107 after it merges main, unedited: on main alone it passes, because main's worker sees no hostile, so it cannot fail first here.
- Two controls with it (rpg-planner, 2026-12-12): the same body under `STARVING_LINE` still does not eat, and with a hostile acting on it it still does not eat.

## Out of Scope
- Rest in place, and the fatigue arrival.
- Everything below the starving line.
- The night search and the night sight settings.

## Acceptance Criteria
- A wounded body at or past the starving line with food in its pack eats with an idle hostile in view, and does not while a hostile acts on it.
- Below the line, and for rest, nothing changes.
- Bible 04 (SURV-07 LAW P), the parity row and `intentional_divergences.md` say it.

## Related Tickets
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT

## Related Docs
- docs/mechanics/04_strategic_cognition.md (SURV-07 LAW P)

## Related Stored Artifacts
- None.

## Related Code Areas
- src/engine/tactical_rest.py, src/engine/tactical_threat.py

## Assumptions / Open Questions
- Answered: the owner said yes, 2026-12-12, #1093 comment 7651230714.

## Durable state, lifecycle and clocks
None expected.

## Implementation Notes
- `meal_is_held_back` (`src/engine/tactical_rest.py`) is the one test both eating steps read: at or past `STARVING_LINE` it is `need_yields`, below it `in_danger`. With no tick it keeps `in_danger`.
- Test change (rpg-planner approved, 2026-12-12): `test_in_danger_reads_a_hit_the_subject_felt.py::test_a_struck_subject_does_not_eat_what_it_carries_in_front_of_its_hitter` moved from hunger 99 to 90, same staging, still no meal. Past the line a hit acts only while the hitter can still reach the subject (divergence 2.207), so under the owner's rule (#1093 7651230714) the stationary hitter 6 tiles away no longer stops the meal. Two rows at 99 added: hitter in reach -> no meal; hitter out of reach -> eats.

- Fresh-eyes review of ebe778f96 (reading only): no crash, cycle or determinism problem. Triaged by rpg-planner with no source change: two limits disclosed (divergence 2.266), two older doc lines pointed to 2.266, two tests added.
- The first run of the gate script on 53330daf6 executed no test: one collection error (a wrong import of the day clock). Fixed in b123d1c36.

## Test Summary
Run on b123d1c36 in a fresh archive (executed, 2026-12-12; `main` then moved to eb424007a, two files under `tests/tools`, not in the tested tree):
- mypy 0 new errors (baseline 1332); code health no new or worse blocking violation; import contracts 17 kept, 0 broken; package registry 0 problems; parity ledger schema 0 rose, 0 new.
- `tests/unit/engine`, `tests/unit/tactical`, `tests/unit/ai`, `tests/mechanic_scenarios`, `tests/architecture` (not slow): 2878 passed, 3 skipped, 6 deselected, 3 xfailed.
- Every test file naming `tactical_rest`, and the gate test of a body starving without a meal: 116 passed, 2 skipped.
- Failing first (the base `tactical_rest.py` under the new tests): exactly 8 failed, 12 passed.
- The base-against-head gate-world measurement (meals and hunger rows) had not run when the ticket was closed; it is reported on the PR, which is not ready to merge until it is in.

## Files Changed
- src: `engine/tactical_rest.py` (`meal_is_held_back`)
- tests: `unit/engine/test_a_starving_body_eats_with_an_idle_enemy_in_sight.py` (new), `unit/engine/test_in_danger_reads_a_hit_the_subject_felt.py`, `unit/tactical/test_surv07_precedence_grid.py` (docstring)
- docs: Bible 04, `intentional_divergences.md` (2.266, pointers in 2.138 and 2.157), parity STRAT-297 and TOWN-198

## Completion Summary
At or past the starving line a body eats what it carries, or at a corpse beside it, unless a hostile is acting on it (owner, #1093 7651230714). Below the line, rest in place and flight are unchanged.

Known limits: a subject whose need or drive profile gives safety pressure above 0.75 still retreats from an idle hostile before reaching the meal; a hit counts as acting for 10 ticks, so a starving body can eat beside an attacker between blows. Both are left to the scored-proposals work (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA).
