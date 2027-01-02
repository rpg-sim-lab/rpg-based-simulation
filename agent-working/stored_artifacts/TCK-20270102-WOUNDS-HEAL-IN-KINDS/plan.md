---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20270102-WOUNDS-HEAL-IN-KINDS
artifact_type: plan
tags: [combat]
---
# Implementation Plan — TCK-20270102-WOUNDS-HEAL-IN-KINDS
## Summary
A hard blow leaves a wound whose kind is a data row chosen by the blow's damage tags and size. The wound carries one new saved number, grown in the pass that gives health back, twice as fast asleep or resting. When it reaches the row's `heal_ticks` the wound leaves the list, the stats are worked out again, and a deep one leaves a scar. Design: `rpg-designer-wounds-heal-v1.md` (owner: rpg-private#2 8287635272). Lines were read at creature-strikes `cacdec718a` and work-stamina `d3a8f4fc86`; build on main after both merge, and find the lines again by name. Nothing was run. Run the design-fit review on this plan before code (new number on a saved record).

## Answers from the code
**1. Who makes and reads wounds.**
| Place | Today | Then |
|---|---|---|
| `engine/combat.py:484` `_get_wound_infliction`; callers `_work_out_hit` :313, area :402, :451 | over 25% of full health, no tags | kind from tags and share (step 2) |
| `engine/rpg_depth.py:96-165` `WoundService` | kind from severity; sums skip `healed` | kind and numbers from the row; sums take all in the list |
| `core/state.py:98-120`, :433, :487 (`asdict`, so in the hash) | `healed`, `scar_created` | both go, `healed_ticks` comes |
| `update_models/combat.py:157` `WoundUpdate`; `engine/patches.py:746` `WoundPatch` | `wounds_heal`, `scars_add`: no producer | both go; only `wounds_add` stays |
| `rpg_depth.py:317` `get_effective_stats` (callers `apply.py:741`, `survivor_rebuild.py:141`, `checkpoint_fields.py:233`) | sums | same one place |
| `engine/level_up_choice.py:89` | counts not `healed` | counts the list |
| `engine/tactical.py:54-86, 412-487` | cover and guard lines on the sum | same lines, restated (step 2) |
| `observability/extraction/vitals.py:90-143` | `wound_healed` looks for the flag on current wounds | **breaks silently when the wound leaves**; new test: id was there, is not now, body alive |

No other reader breaks. `src/api` shows no wound. `local_scars` belongs to regions, and "wounded" in body states, perception and power is a health share; neither is a wound record.
**2. Where it grows.** In `ApplyPath._compute_entity_changes` (`apply.py:196`), directly after `_passive_health_step` in the life-due block, with the same test (`is_asleep(entity) or is_resting_awake(entity.task)`). Not in `natural_healing.hp_gain`: that returns 0 at full health or when starving. On a life-due tick the plan takes every body (`apply_plan.py:371`), scheduled or not, so the scheduler skips none. The compactor sees only updates, so it cannot drop healing. Unwounded body: one test of an empty tuple, and its record is rebuilt each tick for age anyway. Wounded body: one new wound and combat record a tick.
**3. Store the number.** Nothing saved says how many past ticks were slept, so deriving it needs a second saved record. Deriving from the wound's tick would also heal old saves' wounds at once. Store a whole number, `healed_ticks`; read `heal_ticks` from the row, never copy it.
**4. Rows.** New catalog family `combat.wound_kinds`, `data/content/combat/wound_kinds.yaml`, beside `body_states.yaml`. Tags on normal attacks map well: fists and staff bruise (the staff is the game's club); sword, axe, slash, dagger, bow and thorn cut; spark, arcane, moon, water, cold and dragon fire fall to the default cut. Wolves and other beasts strike by `fists`, so they **bruise**. Skill rows have no tags: every skill blow cuts (question 3).
**5. Saves.** Digest `flat-sha256-v11` (both branches stand at v10; take the next free number). An old wound loads with `healed_ticks` 0; its kind becomes `deep_wound` from severity 0.5, else `cut`.
**6. Largest health.** The recompute sits in `_apply_entity_update_to_dict` (`apply.py:712-777`) and runs only for a body with an update, so healing must call it too. `_health_after_recompute` (:181) only caps health, so none is given. One hole: on a level-up it adds `new max - old max`, which would include the max a healed wound returns; step 4 closes it.
**7. Pace.** No place. `walking_clock._paced(base, load, wounds)` takes a factor from held states (`held_pace`, injured 1.4), not points. Leave `speed_penalty` out and name it in ch01 and the divergence.
**8. What says "permanent".**
- Tests: `tests/integration/combat/test_wound_healing_permanence.py` (replaced); `unit/core/test_rpg_depth.py` (:199-268, :468-493, :584-630); `unit/observability/test_event_extractor_vitals.py` (:59-90) and its `unit_corpus.jsonl`; `unit/combat/test_direct_combat_outcomes.py:78`; `unit/combat/test_tactical_wound_scar_wiring.py`; `unit/progression/test_level_up_growth.py:71`, `test_level_up_rounding.py:118`; `integration/optimization/test_apply_plan_parity.py:38`; `tests/architecture/tuning_literal_{allowlist,baseline}.yaml` (`create_wound` rows).
- Docs: `docs/mechanics/01_entity_anatomy.md` §6; `02_combat_laws.md` §5; `damage_formula_contract.md` step 4 (already wrong); `docs/guidelines/intentional_divergences.md` DEV-005 (:2532) and :4545; `docs/engine/contracts/tactical_contract.md` §8; `docs/engine/known_limitations.md:280`; `docs/core/{state,entities,update_intents}.md`; `docs/event_ledger/entity.yaml` ENTITY-018; `docs/compliance/checklist.md` PROG-091, COMB-071..073, 102..105; `docs/world_rules/scenarios/life-body-batch-05.md` LB-S06, LB-S07.
- Parity, `docs/parity_ledger/combat_movement.yaml`: COMB-071..073, 102..105, 290, 296, 314, 315.

## Steps
Each fits one worker run of about 60 minutes. Paths under `src/` unless a top folder is named.
### Step 1 — The rows, no behaviour change
**Files:** `data/content/combat/wound_kinds.yaml`, `content/settings_schema.py`, `content/repository.py`, `content/wound_kinds.py` (new), `content/schema.py:224`, `content/matrix_settings.py:457`, `docs/mechanics/content_usage_matrix.md`.
**Change:** The designer's three rows, plus `default: true` on the cut. `WoundKindDefinition` follows `BodyStateDefinition` (`settings_schema.py:221`); the reader follows `content/body_states.py` (bound once per warmed catalog, error names the file). `kind_for(tags, share)`: None below the smallest `from_share`; else the fitting row with the highest `from_share`; else the default. Load check beside `check_normal_attacks`: known tags, positive `heal_ticks`, `scar_share` 0..1, one default that starts at the smallest `from_share`; then for the tag set of every normal attack, every skill and the empty set, at every `from_share`, exactly one row left.
**Do NOT touch:** combat, state; no new tags on skills. **Goes wrong:** saved world reports under `data/worlds` may list content families; regenerate them, never edit them.
**Verify:** new `tests/unit/content/test_wound_kinds.py`: the table; fire and no tag give the cut; two rows that tie are refused; no default is refused.
### Step 2 — The blow picks the kind
**Files:** `engine/combat.py`, `engine/rpg_depth.py`, `engine/tactical.py`, the two tuning-literal files.
**Change:** `_get_wound_infliction` takes the tags: `normal_attack_row(strike.normal_attack_id).damage_tags` (`content/blow_settings.py`), or none for a skill or area blow. Never read the weapon again at landing. `create_wound` takes the row; the numbers are `weakens` x severity, attack and defence as fractions, pace and largest health as today (question 1). `get_effective_stats` stops cutting summed attack and defence to whole numbers. The 0.25 in code goes: the smallest `from_share` decides (question 2). Restate the two tactical lines so they still mean shares 0.6 and 0.4.
**Do NOT touch:** damage, the health share lines, `local_scars`. **Goes wrong:** a smaller wound now costs a little attack, so arena numbers move a little.
**Verify:** red first in `test_direct_combat_outcomes.py`: a sword's 30% blow says PIERCE today, must say cut; staff, skill and area blow; exactly 25%; 20% leaves nothing; the tactical tests hold at the same shares.
### Step 3 — The record, the save, the hash
**Files:** `core/state.py`, `core/update_models/combat.py`, `core/updates.py`, `core/builder.py`, `engine/patches.py`, `engine/rpg_depth.py`, `engine/level_up_choice.py`, `engine/checkpoint.py`, `checkpoint_fields.py`, `checkpoint_schema.py`, `perf/benchmark_record.py`.
**Change:** Append `healed_ticks: int = 0` to `WoundState` and `max_hp_penalty: int = 0` to `ScarState` (the scar sum and `get_effective_stats` read it). Remove `healed`, `scar_created`, `wounds_heal`, `scars_add` and their readers. For saves: name the removed fields in `REMOVED_FIELDS` (`checkpoint_schema.py:25`); a `CONVERTERS` entry for `WoundState` sets the new kind; `FIELD_RULES` rows fill both new fields with 0. `load_payload` resets only the bodies' cached dicts: reset the combat record's too. A kind the data no longer has reads as the default row. Digest v11: comment line, `benchmark_record.py:119`, and the three docs that name v10.
**Do NOT touch:** saved penalties of old wounds; older field rules. **Goes wrong:** a field put before others shifts every old save; append only.
**Verify:** checkpoint tests: a save with a PIERCE (0.3) and a CRUSH (0.9) loads as cut and deep wound at 0; round trip keeps `healed_ticks`; the hash differs when only it differs.
### Step 4 — Healing
**Files:** `engine/wound_healing.py` (new, pure), `engine/apply.py`, `observability/extraction/vitals.py`.
**Change:** `heal_wounds(wounds, scars, resting, ticks, tick)` returns both tuples and whether one left. Add `ticks x (2 if resting else 1)`, `ticks` = lifecycle cadence, so a day stays a day. At `heal_ticks` drop the wound; with `scar_share` above 0 add scar `s_<wound id>` with that share of its numbers; above 5 scars drop the smallest sum, then the older tick, then the id. The factor 2 and the 5 go in data. Dead bodies heal nothing; starving ones do.
Other writers of `combat` in the same pass: health step (before), readiness (after), `CombatPatch` and `WoundPatch` (after), recompute, `settle_body_states` (last). All read `changes.get("combat", ...)`; the new step must too, and never write back an earlier copy. A wound added this tick starts next tick.
Lift the recompute into one helper, run once after the update when stats are dirty **or** a wound left, also with no update. Work out `level_max_rise` without what the healed wound gave back. `wound_healed` and `scar_gained` compare id lists.
**Do NOT touch:** `hp_gain`, goals, hunger. **Goes wrong:** when largest health returns, a body just over 70% can turn "injured" (69/97 to 69/100); harmless, note it. `drain_pending_triggers_at_teardown` runs one extra pass at a run's end, as it already does for health.
**Verify:** new `tests/unit/engine/test_wound_healing.py` (pace, rest, cap and ties, two leaving at once, full health, starving, dead); apply tests: body with no update; level-up on the healing tick; current health unchanged; the event fires once.
### Step 5 — The scene in the real kernel
**Files:** `tests/mechanic_scenarios/test_wounds_heal_in_kinds.py` (new, `run_scenario`, rows with small `heal_ticks`); delete `test_wound_healing_permanence.py`.
**Change:** A person and a wolf each take 30% from a staff, 30% from a sword, 60% from a sword, struck by real blows. Bruise gone first, cut later, deep last with one scar; stats return to full, less the scar. Controls: the same body asleep needs half the ticks; 20% leaves nothing.
**Do NOT touch:** engine code; a fault found goes back to step 4. **Goes wrong:** bodies fight on, flee or sleep by themselves and spoil the count; part them after the blows.
**Verify:** red first on main (wound says PIERCE and never leaves), then green; also `test_a_level_up_keeps_the_wounds.py`, `test_a_wounded_archer_keeps_its_reach.py`.
### Step 6 — The daily count, docs, parity
**Files:** `observability/review_record_rows.py:55`, `tools/test_architecture/nightly_batch_activity.py`, one new `daily_report_wounds.py` with its caller, all docs and parity rows under answer 8.
**Change:** Add `wounds` (sorted kinds) to `body_fields`: a row is written when it changes, and `healed_ticks` stays out or every wounded body writes each tick. The batch counts, by day and kind, bodies wounded at any time and share of body time wounded, fighters apart (struck or struck at that day). One table. Older batches without the field show a dash. One new divergence (next free, at least 2.368) replaces DEV-005 and names: 25% counts, no pace, skills cut, old saves, starving.
**Do NOT touch:** SimQ weights; the events are already named there and no pillar reads them.
**Verify:** `test_daily_report*.py`, `test_nightly_batch_activity*`, `test_the_review_record_through_the_real_kernel.py`, doc and parity checks.

## Scope Guards
No burns, poison, body parts, bleeding, healer, herb, "nurse my wound" goal or pace change. No tuning of first values. No skill tags, no change to health healing, hunger, `local_scars`, `injured` or SimQ weights.
## Dependency Map
1 > 2 > 3 > 4 > 5; step 6's docs need 4, its count needs only 3. Steps 2 to 4 share `rpg_depth.py`: one worker at a time. Merge all six together.
## Acceptance Criteria Map
| AC from ticket | Step(s) | Test |
|---|---|---|
| 1 kind from data, load check | 1, 2 | `test_wound_kinds.py`, `test_direct_combat_outcomes.py` |
| 2 heals, twice as fast at rest | 4, 5 | `test_wound_healing.py`, scene |
| 3 stats return, health does not jump | 4, 5 | apply tests, scene |
| 4 scar only from deep, at most 5 | 4, 5 | `test_wound_healing.py`, scene |
| 5 old saves load, hash covers the number | 3 | checkpoint tests |
| 6 events once | 4 | `test_event_extractor_vitals.py` |
| 7 daily count by kind | 6 | `test_daily_report*.py` |
| 8 docs, divergence, parity agree | 6 | doc and parity checks |
## Rulings (rpg-designer, 2027-01-01; they win over the steps' text)
1. Fractions for attack and defence; a scar also lowers largest health, by at least 1 for a deep wound.
2. From 25% of full health, 25% included.
3. A physical skill takes the tags of the normal attack the body would strike with at that moment; a magical skill, or a physical one where that attack is magical, takes the default row. The tags are taken when the blow begins and carried like `normal_attack_id`, never read at landing. No tags on skill rows. Area blows: the default row.
4. No claw row here: beasts without a row of their own bruise; rows for bite and claws come with TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK. Named in the divergence.
5. Starving does not stop a wound from healing.
## Design-fit: FIT_WITH_NOTES (2027-01-01); rpg-planner's rulings on the notes (they win over the steps' text)
1. Step 2: the two tactical lines (taking cover, guarding an ally) read the summed `severity` of unhealed wounds (0.6 and 0.4). Scars leave both lines: a scar already lowers the stats, and it never goes, so a healed ally would be guarded for life. Step 4 tests that a healed body with five scars is not guarded. Two wounds of 25% pass the guard line; say so in the contract page.
2. Step 2: the share is worked out once from the exact damage and used for the edge, the kind and the severity. Today severity is cut to whole damage.
3. Step 1 also brings the two other numbers into the same settings file with schema and load check: the rest factor (2) and the most scars (5).
4. Step 3: `ScarState.max_hp_penalty` is a fraction, like the wound's; the sum is rounded once.
5. Step 3, old saves: the converter falls back to the default row for a severity just under 0.25, takes the kind from the data and not from words in code, and sets `healed_ticks` itself; the scar row stands before the `base_range` row, whose fill works out the stats; the two fields of `WoundUpdate` are named as removed too.
6. Step 4: `heal_wounds(wounds, scars, amount, tick)`; the apply step works out the amount (ticks x rest factor). A herb or a healer later changes the amount only.
7. Step 4: `level_max_rise` = new max - old max - (whole-number loss of largest health by wounds and scars just before the heal step - the same just after). A wound added this tick counts as today.
8. Step 4: `take_off_what_left` comes first in an `or` chain and changes the record, so it is called on its own line on every update, before the recompute is decided; test a take-off on a healing tick. No healing on a tick whose losses end the body.
9. "Never heal through an EntityUpdate" holds for natural healing. A later healer sends progress for a wound id in `WoundUpdate`, and the same apply step alone ends the wound. Not built now.
10. Runs: 1+2 | 3a fields and removals, 3b saves and digest | 4 with the events last | 5 | 6a daily count, 6b docs, divergence, parity.
11. In the PR and the daily count: wounds per wounded body, and time spent guarding or in cover.
## Built differently from the step text (steps 1 and 2)
1. Step 1: one record of a one-record family with `kinds` rows, not one record per kind, so the rest factor and the most scars sit in the same file with its schema.
2. Step 2: the cover line's health share (0.4) and both wound severity lines are fields of the same file: without the scar bump a bare 0.4 compare literal would stay, which the tuning gate counts as new.
3. Step 2: a skill's damage tags are worked out at the strike; no new saved field.
4. Step 3: the two events already read the id lists (planner ruling 10); step 4 keeps only their tests through the real apply. `test_wound_healing_permanence.py` is deleted in step 3, not 5. The digest is v13 (main took v12).

5. Step 4: the recompute helper is a module function in `apply.py` (the class is at its length limit); the passive step reads the health it needs from the combat record, not from an argument.
6. Step 5: the scene's rows are given to the reader, not written into a catalog; strikers are staged as just hit so that a wolf may be struck; no red run on main.
7. Step 6: the count reads `wounds` from the review record; time in cover is not shown (the record does not tell it apart); the compliance checklist is historical and left unchanged.

## Anti-Drift Notes
- Wrong in play if most fighters are always wounded: wounds have no limit in number, and a body at full health does not rest for a wound, so it heals at the waking pace plus its nights.
- Fights after a pause are longer, since bodies return to full strength; level-up points lean less on "wounded". Show both in the world comparison.
- Never heal through an `EntityUpdate`: the compactor or a skipped turn could lose it. No second sum of wounds outside `WoundService`.
