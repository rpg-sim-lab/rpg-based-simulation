---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH

## Title
A level-up in the middle of a fight restores a killer to full health

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 4; src <50; layers 1

## Request Summary
In the trace of a goblin that killed 14 of 16 townspeople (hero_guild_routing, seed 43), it rose a level at tick 431 with 33 health and stood at 129 afterwards. The rule is written that way, so it is not a bug. It lets a killer meet each next victim fresh.

Second evidence, the first daily batch with the scored brain (run 51853933233, main 19770e06f, 24 runs). Health is not recorded, so it is modelled from the hits taken, the level rows and the natural healing rate at its awake speed, with 20 to 40 health added per level:

| Kind | Bodies, of them levelled | Level-ups | Hurt by a tenth or more at the level-up | Missing health restored by level-ups | Natural healing, at most | Not explained by either |
|---|---|---|---|---|---|---|
| Undead | 61, 42 | 61 | 38 to 40 | about 1,900 | about 1,000 | 3 to 67 |
| Orcs | 60, 32 | 45 | 29 | about 2,150 | about 1,300 | 9 to 56 |

Almost every level-up came within 50 ticks of the body's own fight; a further blow by or against the body followed within 50 ticks in 23 of 61 (undead) and 17 of 45 (orcs). On this evidence rpg-designer asked for the owner question to go out now.

## Scope
rpg-designer's rule (2026-12-26; read in chapter 01, nothing run). It replaces the earlier "only in an open fight": most combat experience is paid when a fight closes, so the level comes just after the fight.
- On a level-up maximum health rises by what the level gives and current health by the same amount. Missing health stays missing. Every kind, every way of gaining a level.
- Stamina keeps its refill. Everything else about levelling stays.
- Chapter 01 "Level Up Rewards" (Restore) changes in the same PR, with a new divergence entry; 2.259 stays as history.
- Order: its own PR; not in one daily run with TCK-20261226-A-NEARLY-DEAD-FOE-IS-JUDGED-AS-STRONG-AS-ONE-AT-JUST-UNDER-HALF-HEALTH.

## Out of Scope
- The goblin's strength, and how much XP a kill gives.

## Acceptance Criteria
- [x] The owner has answered yes (#1093 8083793468).
- [x] A wounded body that levels gains only the added health; twice in one tick: the sum of both.
- [x] A body at full health is still at full health after a level.
- [x] A body that levels in the tick it is killed stays dead.
- [x] An undead and a person give the same result, in the real kernel, with the refill as the control.
- [x] A level that adds no health leaves health unchanged.
- [x] The PR body discloses: people lose the refill too, and hurt people stay weak longer after a fight.

## Related Tickets
- TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK

## Related Docs
- docs/mechanics/01_entity_anatomy.md (Level Up Rewards)
- docs/guidelines/intentional_divergences.md (2.259)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH/

## Related Code Areas
- src/engine/apply.py, src/engine/evolution.py, src/engine/level_up_choice.py

## Assumptions / Open Questions
- rpg-designer prefers the change (2026-12-25), but it alters the Bible, so it is an owner question.
- Not checked: whether tick 431 fell inside a fight or between two victims. Fight XP is paid when a fight closes; only the small kill bonus lands at the blow.

## Durable state, lifecycle and clocks
No new state expected: whether a fight is open is already recorded.

## Problem
A strong body that kills one person at a time gets a full recovery from the killing itself. A level set health to the new maximum (`src/engine/apply.py:716`) after adding 20 health per level (`src/engine/evolution.py:114`).

## Approach
A body keeps its wounds and gets only the rise of maximum health (#1093 8083793468, 2026-12-26). Both the refill and the 20 health per level are removed; stamina still refills; own PR.

## Revert Path
Revert the PR that lands it.

## Implementation Notes
- `_health_after_recompute` (`src/engine/apply.py`) adds `max(0, new maximum - maximum at tick start)` on a real level rise; nothing for a body the tick's losses ended; never above the maximum.
- `hp_per_level` is removed (field, data, doc lines, test rows); `progressionsettings.v3` to `v4`.
- No second place refills health on a level: `max_hp` / `evolution_level_set` under `src` show only this apply block; `EvolutionSystem` wrote the 20. `src/domains/campaigns/survivor_rebuild.py:139` builds a survivor at full health between campaigns, which is not a level-up.
- A gear or attribute change in the same tick as a level is part of the same rise; an AP vitality act's own `hp_delta` is applied beside it.
- SimQ: a level is recorded by the `level_up` event; no event shows the health kept. No event added.

## Test Summary
Host run q955 on 73e137d09: 5355 passed, 7 failed, mypy clean. The seven, per rpg-planner's ruling (the corrections ran in q962 and q970):
- `test_xp_without_a_level_does_not_refill.py`, four rows (wounded, two levels, full body, no rise): the helper body's maximum of 500 is not the derived one, so the recompute lowered it. The level rows now use a body with the derived maximum.
- `test_body_states.py`, `test_a_level_up_refill_leaves`: asserted the refill. Now two rows (the rise carries the body out of the state; it falls short), named `test_a_level_up_adds_only_its_rise_and_the_state_follows_the_new_share`.
- `test_level_up_keeps_kind.py`: expected 20 health. Now asserts no health is written; named `test_levels_and_stats_rise_on_a_crossing_and_no_health_is_written`.
- `test_defeat_deaths_are_recorded_in_unscripted_corpus_play`: over its time limit; main's version (new seed order) taken unchanged by the merge of 5561bdd4c.

Host run q962 on ec1edc085: 4388 passed, 0 failed.
Host run q970 on c847e06ee (main 44bb2e132 merged; all mechanic scenarios, @slow included): 9663 passed, 2 failed, mypy src nothing new. Both reds are known and have an owner:
- the birth test of `test_reproduction_cohort_seeding_corpus.py` waits for a birth by chance in one world and seed (TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE; red on an older main too with the load governor pinned);
- `test_worker_lifecycle_in_process` reads the memory of a test process that already ran thousands of tests; it passed in the short job q967 on the recover head. Its repair is on rpg-planner's branch.

Existing tests changed, with the reason:
- `test_xp_without_a_level_does_not_refill.py`: the level row asserted the refill; replaced by the wounded, two-level, full, killed and no-rise rows.
- `test_xp_without_a_level_does_not_refill_through_the_real_tick.py`: D' asserted the refill.
- `test_losses_settle_before_heals.py`: the `level_up` row expected the maximum; `evolution.evaluate` leaves `HEAL_WRITERS`.
- `test_progression_settings_in_data.py`: `hp_per_level` rows removed; a level now writes `hp_delta` 0.
- `test_leveling.py`: comment only.
- `tests/helpers/xp_refill_scenes.py`: unused `is_refilled` removed.

New: `tests/mechanic_scenarios/test_a_level_up_keeps_the_wounds.py` (person and undead, control is the old refill through a small patch).

## Files Changed
- `src/engine/apply.py`, `src/engine/evolution.py`, `src/content/schema.py`, `src/content/progression_settings.py`
- `data/content/progression/progression_settings.yaml`
- `docs/mechanics/01_entity_anatomy.md`, `docs/mechanics/02_combat_laws.md`, `docs/mechanics/attribute_progression_contract.md`, `docs/guidelines/intentional_divergences.md` (2.323, note on 2.259)
- the tests listed above

## Completion Summary
A level-up raises maximum health and current health by the same amount, so a wound stays as large as it was. The refill to full and the extra 20 health per level are gone; stamina still refills. Shown for a person and an undead in the real kernel, with the old refill as the control.
