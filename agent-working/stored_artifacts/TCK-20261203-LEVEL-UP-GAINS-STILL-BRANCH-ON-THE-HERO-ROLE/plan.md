---
status: active
layer: mechanics
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE
date: 2026-12-24
tags: [progression]
---

# Plan: level-up growth chosen by bravery, no role read for points or attributes

Ruling: rpg-designer 2026-12-24 (sha256 69ca704f), accepted by rpg-planner. **No code until the owner's answer arrives.**

## Rule
- Wits band of `species_of(entity)` medium or more: strength = half-up(S x (1 + w x (2 x bravery - 1))), vitality = S + V - strength, endurance = E.
  S, V, E come from `attribute_gain_per_level` (5, 5, 2); w = 0.6. Below the band, or an undeclared species: S, V, E as written.
- Bravery 0 / 0.1 / 0.5 / 0.9 / 1 gives strength 2 / 3 / 5 / 7 / 8.
- No AP, no milestone extra, `unspent_ap` untouched, `hp_per_level` unchanged, level cap unchanged.
- Skill grant unchanged, including its HERO role read. It is the one role read left in the level-up.

## Steps
1. Merge origin/main (expects #1292's rename of the phase8 progression test).
2. Data: add `level_up_bravery_weight: 0.6`; remove `ap_per_level`, `milestone_every_levels`, `milestone_ap`; `progressionsettings.v3`.
   Schema bounds the weight to [0, 1] so strength stays in [0, 2S]. Update loader and the matrix.py text.
3. Decision: new `src/ai/level_up_choice.py`, one pure function (entity, settings) -> per-level `LevelGrowth(strength, vitality, endurance, bravery, chose)`. Reads only.
4. Apply: `EvolutionSystem.evaluate` calls it once, applies `int(per_level x aptitude x levels_gained)` to every levelling body, and keeps only the skill loop under the role read.
5. One home for levelling: `LevelingService.process_progression` only adds XP; delete `_execute_level_up`; `RewardPatch` stops copying level, points and AP from it beyond the added XP.
6. Record (below), Bible 01 + attribute_progression_contract + settings comments.
7. Amend the ticket: criterion 1 covers points and attributes only; the skill role read and the allowlist entry move to TCK-20261224-SKILL-BLOWS-...; file that draft in `agent-working/tickets/todos/` and list it in the PR body.

## Several levels at once
Rounding is once, on the per-level split; bravery cannot change between levels inside one tick. n levels give n x the same split.
The `int()` for aptitude stays as today (once, over all levels); aptitude is 1.0 for every body now.

## Points already held
A loaded checkpoint or campaign survivor keeps its `unspent_ap`: no migration, no spend, no new grant. Nothing spends it today (no ALLOCATE_AP producer; conversion flag OFF).

## Where split and bravery are recorded
On the existing `level_up` event: payload gains `strength, vitality, endurance` (per level granted), `bravery`, `chose`.
Carrier: a typed optional `level_growth` field on `IdentityUpdate`, kept by `merge`, read by ProgressionShaper. Not applied to entity state; no new durable state.
- Rejected: recompute in the shaper (could differ from what was applied); read the tick's attribute delta (merged with other sources); a free-form property.
- The values are the grant before the attribute cap clamp.
- The rollback extractor path (push shapers OFF) keeps `new_level` only.

## Design-fit review: your call
The plan adds one update-record field and a new engine -> decision-layer call. I read #1093 7800006115 as triggered (cross-domain seam); please confirm before code.

## Bodies with bravery unset (0.0 = silently most timid)
Set: world compiler, `ArchetypeEntityFactory.build_entity` (and `build_risen`), `build_newborn`, `WorldEntitySpawner`. Survivor rebuild copies the record, 0.0 only if the key is missing.
Unset:
- `EntityGenerator.spawn_monster`: camp respawn (`creature_territory`, so goblins and orcs), dragonkin boss occupant, world boss, calamity.
- `EntityGenerator.spawn_magical_demonic_entity`, `spawn_hero`, `spawn_goblin` (the last two have no caller under src/).
- `domains/campaigns/runner.py` lab heroes (human).
**Recommended:** set personality in these builders with the existing `build_personality_for_entity` (own keyed draw, no shared stream), in this PR.
It also changes how those bodies fight (flee, press-on, action style), which today is a defect of the same kind already fixed twice. Alternative: file a ticket and leave them at 0.0. Your decision.

## Behaviour change (PR body)
Heroes start growing from levels (same 12 per level as others) and stop receiving AP and milestone AP. Medium-wits bodies lean by bravery at the same total. Small wits unchanged.

## Scope guards
No skill, damage, XP or cap changes. Do not reuse `execute_allocate_ap`. No parity ledger or divergence edits in this PR (milestone batch); list them in the PR body: progression.yaml AP and skill rows, DEV-004, PROG-01 note. `mechanisms.yaml` content is rpg-planner's.

## Acceptance criteria map
1 (amended): steps 3-5, test_plan T2-T3. 2: step 5, T5. 3: test_plan "Expectations that move"; allowlist stays for the follow-on ticket.

## Revert path
Revert the PR. No saved-state format change; checkpoints load either way.
