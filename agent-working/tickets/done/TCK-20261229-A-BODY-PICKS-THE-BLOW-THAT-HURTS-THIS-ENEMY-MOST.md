---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST
phase: done
date: 2026-12-29
tags: [combat]
---

# TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST

## Title
A body picks the blow that hurts this enemy most, before every blow

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 9; src 80-160; layers 2

## Request Summary
Split off TCK-20261227-SKILLS-BY-NATURE-AND-NEED by rpg-designer (design v6, #1093 8122652005). While planning it a defect came up: a body chooses a skill only for the first blow of a fight. Every later blow is queued as a plain one before the choice is asked. A bite "about once in six blows" would never come.

## Scope
1. The choice is asked for every blow, also for the one that waits for readiness.
2. Among the plain blow and the skills that are in reach, affordable when the blow is chosen and rested when it lands, the body takes the one that does most damage to this enemy by the damage formula, not the largest power number. The plain blow wins a tie, then the lower skill id.
3. A skill's own reach counts, longer or shorter than the body's.
4. Rest time of a blow skill: about six blows, in data.
5. Owner (#1093 8142743587): "Initial skill selection can remain focused on damage-oriented skills; broader utility-based evaluation can follow later."

## Out of Scope
Cost, finishing blow and combinations (part 2b); who learns a skill; keeping a distance because of a longer skill.

## Acceptance Criteria
- [x] Real kernel, default flags, two kinds: in a long fight the skill lands about every sixth blow, again and again; the control without the skill strikes as often and never lands one.
- [x] Attack below and above the crossing point of Fireball and Power Strike; the plain blow when no skill is better.
- [x] A skill of reach 2 on a body of reach 1 is used at 2 tiles and refused at 3; choice and legality agree.
- [x] There is one function that chooses a blow.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC (part 2c)
- TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT (goes first)
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (goes after)
- TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE (uses the same function)

## Related Docs
docs/mechanics/02_combat_laws.md; docs/plans/systemic_world/character_building_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST/ (investigation, plan, test plan; written before the work by rpg-designer)

## Related Code Areas
src/engine/blow_choice.py (new); src/engine/tactical.py; src/engine/tactical_hold.py; src/engine/legality.py; src/engine/combat.py; src/engine/domain/skill_actions.py; data/content/progression/skills.yaml

## Assumptions / Open Questions
- Needs a design-fit review on its plan: a shared mechanism.
- The defect was read in the code, not run; the planner runs the new scene once on the base commit to show it.

## Durable state, lifecycle and clocks
Nothing new is stored. The rest of a skill is the tick already kept on the body.

## Problem
A skill lands only as the first blow of a fight, and the choice among skills looks at the wrong number.

## Approach
One read-only function that picks a blow; the swing that waits carries what it picked.

## Revert Path
Revert the pull request.

## Implementation Notes

- One choice, `blow_choice.choose_blow` (= `hardest_blow(blows_ready(known_blows(...)))`), asked in `tactical.py` before the one legality question; a held swing gets the chosen words from `Blow.order()`.
- Smallest changes against plan.md, to pass the code health gate without a baseline row: `held_swing_update` reads the chosen skill from the carried payload words instead of taking a `Blow` argument; `resolve_skill_usage` reads the skill's reach from its row by `skill_id` instead of taking a `reach` argument.
- Tests changed because they stated an old rule: `test_set_order_follows_no_hash_seed.py` (the picker is `hardest_blow`; "higher power wins" is now "more damage wins"; the tie test keeps its name because the parity ledger points at it), `test_skills.py` and `test_rpg_advancement.py` (rest 60), `test_act_proposal_effects_once_through_the_real_tick.py` S3 (rest 60; the clock is moved to the rest's end).
- The builder saw no scene red: the commit titled "Scenes first, red" names what the scenes would show, not a run. The planner runs them on the base commit before the close (Test Summary).
- `docs/parity_ledger/combat_movement.yaml` COMB-264 and COMB-265 still name the removed `pick_highest_power_skill` and "highest power": for the milestone's ledger pass.

- Known and left for the ticket that gives a kind a skill of reach 2 (TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY): the wait for a quarry and the hold in a narrow place still ask the body's own reach. Every shipped blow skill has reach 1, so nothing differs today.

## Test Summary
- 2026-12-29: lifted onto main without the level-up change, which the owner holds (#1093 8170315719). No line of logic changed; checked again on the host, result in the pull request.

New: `tests/mechanic_scenarios/test_a_body_picks_its_blow_before_every_blow.py` (real kernel, human and orc: the skill again and again, control without it, two skills, save and load in a held skill) and `tests/unit/combat/test_blow_choice.py`. 
- On the code before this change (q1052) all seven rows of the first file fail: a skill lands once and then never again, or no skill is held.
- On this code (q1053) both files pass: 42 passed.
- Tick time, 60 bodies fighting, best of five: 66.6 ms before, 65.6 ms after: no slower.
- Full check together with the two changes below it: 10,341 passed, 2 failed, 4 skipped; 976 world scenes passed (5 expected failures) on f4f5b2dbbf. One failure was this change's: two numbers in the new module had no ruling. Ruled by rpg-planner: the rounding slack is no tuning value, full readiness is the law of chapter 02. The other was a test row of the change below. The recheck on 21d96e391a (`tests/unit/actions`, `tests/unit/combat`, `tests/architecture`): 717 passed, no new mypy error.
- Code health OK, 17 import contracts kept.
- 2026-12-29: Joint host check on 57d902e695, the top of the three stacked skill changes after the lift onto main: 10,292 passed in units and integration, mypy 0 new errors; 1,628 passed in the world scenes, progression and simulation quality, 1 failed (the birth test that hangs on chance, already listed as known on main). Main 765faba3fc was merged in after it.

## Files Changed

`src/engine/blow_choice.py` (new), `src/engine/{tactical,tactical_hold,legality,combat}.py`, `data/content/progression/skills.yaml`, `docs/mechanics/02_combat_laws.md`, `docs/guidelines/intentional_divergences.md` (2.330), `registries/mechanisms.yaml`, the tests named above.

## Completion Summary
A body asks before every blow which of its blows does most damage to this enemy, held blows included, so a skill lands about every sixth blow instead of once a fight. The choice is one read-only function that later changes extend with data.
