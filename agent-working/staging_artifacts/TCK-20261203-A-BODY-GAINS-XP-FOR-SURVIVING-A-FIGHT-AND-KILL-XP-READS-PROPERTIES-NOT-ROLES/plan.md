---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES
artifact_type: plan
tags: [progression]
---

# Plan: a body gains XP for surviving a fight, and the kill bonus reads level and power band

- **Sources:**
  - owner #1045 7367991071 (Q1 A fight + kill XP, Q2 A steady, Q3 correctness bar);
  - the designer's design read d76a8c28;
  - rpg-planner's dispatch rulings 1-6.
- **Findings and line numbers:** investigation.md (on 078210b4b).
- **Branch:** rpg-fight-xp-and-property-kill-bonus, off 078210b4b, carrying 444e54c30 (the step 1 review record).
- **Phase:** plan only. No code until rpg-planner has read this and the owner asks in §9 are answered.

## Decisions for rpg-planner (my proposals; each is yours to rule)
- **D1, the blow record (forced by investigation §3):** CombatUpdate.merge keeps only the last hit's attacker. So a new field, `CombatUpdate.fight_blows: Tuple[FightBlow, ...]`, concatenates in merge, and every resolve site appends one FightBlow per landed blow.
  - The new pipeline phase copies each blow onto the attacker's update. CombatPatch then writes the record on both sides from that one typed field (ruling 1).
  - Alternative: each of the 4 call sites also builds an attacker-side CombatUpdate. That gives the same result in 4 places; I recommend the single phase.
- **D2, files:** two new src files.
  - `src/progression/combat_xp.py`: the pure grant functions, which the AC 3 scan reads.
  - `src/engine/pipeline_phases/fight_record.py`: `FightRecordPhase`.
  - This moves the mechanism-registry pin `scope_files` 405 → 407. That is an owner ask (§9 C). FightRecordPhase is a wider-tier candidate, so it needs an `implemented_by` binding, which is your call in mechanisms.yaml. My proposal: the `evolution` entry, or a new `fight_xp` mechanism.
  - Alternative with no pin change: put the functions in src/progression/leveling.py and the phase in src/engine/pipeline.py. I recommend the new files.
- **D3, the grant terms:** a typed `XpGrant` record (kind FIGHT or KILL, and the terms per opponent) on a new field `ResourceTransferIntent.xp_grant`. It is what makes "every XP point traced" testable. Intents are never checkpointed (investigation R4), so there is no digest change from it.
- **D4, rounding:** half up, `floor(x + 0.5)`, once per grant, with a minimum of 1 when the factor is above 0. The designer wrote `int(round())`, which is half-to-even (22.5 → 22). I propose half up so 22.5 → 23 reads as expected. The values in investigation §6 use half up.
- **D5, own level and band:** read at grant time, from the tick-start state. An opponent's level and band are copied at the first blow (designer §1).
- **D6, counted opponents:** the first `fight_xp_max_opponents` in first-blow order, which is deterministic.
- **D7, the classification after step 2:** it keeps category, source and gold (ruling 3), loses `xp_multiplier`, and still feeds the REWARD_SOURCE/REWARD_CATEGORY trace keys. Flagged for your gold follow-up: its gold fields have no reader in src today (investigation §2).

## 1. Data: data/content/progression/progression_settings.yaml
- **Retired:** `kill_xp_per_victim_level` and `kill_transfer_xp_per_victim_level` (ruling 2).
- **Added**, with the designer's §4 values as first guesses (ruling 5) and a comment that step 3 tunes them:
  - `fight_xp_base: 5`
  - `kill_xp_bonus: 10`
  - `fight_quiet_ticks: 30`
  - `fight_xp_max_opponents: 3`
  - `level_factor_min: 0.25`, `level_factor_max: 3.0`
  - `band_weight: {small: 1.0, medium: 1.5, large: 2.25}`
  - `band_factor_min: 0.25`, `band_factor_max: 3.0`
- **Schema** (`ProgressionSettingsDefinition`, src/content/schema.py): strict fields with these validators:
  - the band_weight keys must be exactly PROPERTY_BANDS, each a float > 0;
  - each min must be > 0 and <= its max;
  - fight_xp_base and kill_xp_bonus must be ints >= 0;
  - fight_quiet_ticks must be an int >= 1, and fight_xp_max_opponents an int >= 1.
- **Accessor** (src/content/progression_settings.py): the same fields. band_weight is a MappingProxyType. There is still no code default.

## 2. State and updates (Durable State Rule; ruling 1)
- **src/core/state.py**, frozen and slotted:
  - `FightOpponent(opponent_id: int, level: int, band: Optional[str], dealt: int, taken: int)`;
  - `FightRecord(opponents: Tuple[FightOpponent, ...], started_tick: int, last_blow_tick: int)`;
  - `CombatComponent.fight_record: Optional[FightRecord] = None`, appended after `_canonical_cache` (checkpoint rule);
  - to_canonical_dict gains `"fight_record"`: None, or opponents as a list of dicts plus the two ticks.
- **src/core/update_models/combat.py:**
  - `FightBlow(attacker_id, defender_id, damage, tick, attacker_level, attacker_band, defender_level, defender_band)`, frozen;
  - `CombatUpdate.fight_blows: Tuple[FightBlow, ...] = ()`, concatenated in merge;
  - `CombatUpdate.fight_record_clear: bool = False`, OR in merge;
  - both counted in is_noop.
- **src/engine/patches.py, CombatPatch.apply:**
  - `fight_record_clear` is applied first.
  - Then, for each blow where the entity is the defender: opponent = the attacker, `taken += damage`.
  - Where the entity is the attacker: opponent = the defender, `dealt += damage`.
  - A new opponent is appended with the level and band from the blow. `started_tick` is set when the record opens, and `last_blow_tick = max(…, blow.tick)`.
- **Checkpoint:**
  - a FIELD_RULES row `FieldRule("fight_record", _combats, "fight_record", fill=None-lambda, ruling=…, record="CombatComponent")`, with a `_combats` iterator;
  - PROOF_DIGEST_SCHEME becomes "flat-sha256-v6", with a v6 line in its comment;
  - HashScheme gains FLAT_SHA256_V6.
- **Lifecycle:**
  - opened at the first blow;
  - extended by each blow;
  - closed by the phase (§3) with a grant and a clear;
  - cleared with no grant when the body is dead;
  - no other writer.

## 3. The phase: FightRecordPhase.resolve(state, update)
It sits in pipeline.py just before `resource_transactions`, after `paid_information`, and runs every tick with no flag.
1. **Route blows:** for each entity update whose CombatUpdate has a blow with `defender_id == entity_id`, merge `CombatUpdate(fight_blows=(blow,))` into the attacker's entity update.
   - Only defender-side blows are routed, so no blow is routed twice.
   - A missing attacker update is created.
2. **Close fights:** for each body in tick-start state with `combat.fight_record` set, in id order:
   - **dead**: not alive at tick start, or `alive_set is False` in this tick's update. It gets `fight_record_clear`, with no grant (AC 2).
   - **ongoing**: a blow involving it in this tick's update. It is skipped.
   - **ended**: `tick - last_blow_tick >= fight_quiet_ticks`, or every opponent is gone (not in state, not alive, or lifecycle inactive). It gets `fight_record_clear` plus a `ResourceTransferIntent`:
     - `source_id = f"fight:{id}:{started_tick}"`, `source_kind="COMBAT"`, `transfer_kind="FIGHT_XP"`, `is_group_required=False`;
     - `xp_reward = fight_xp(record, body, settings)`;
     - `xp_grant` = the terms.
   - The grant and the clear sit in one update, so it is applied once.
3. **The transfer** then goes resource_transactions → IdentityUpdate → evolution, the same path as a kill (investigation §1).
- **trust.py:** "FIGHT_XP" is added to blocked_transfer_kinds.

## 4. The grant functions: src/progression/combat_xp.py (AC 3 scans this module)
- `power_band(entity) -> Optional[str]`: `get_kind_properties(species_of(entity))[0].power`, or None. This is a property lookup; no name is compared.
- `xp_factor(opp_level, opp_band, own_level, own_band, s)`:
  - `clamp(opp_level / own_level, level_factor_min, level_factor_max)`;
  - times `clamp(band_weight[opp] / band_weight[own], band_factor_min, band_factor_max)`;
  - the band term is 1 when either band is None.
- `kill_xp(killer, victim, s) -> (int, XpGrant)`: `kill_xp_bonus × factor`, rounded as D4.
- `fight_xp(record, body, s) -> (int, XpGrant)`: the sum over the first max_opponents of `fight_xp_base × factor`, rounded once (D4).
- `XpGrant(kind, terms: Tuple[XpGrantTerm, ...], amount)`, where XpGrantTerm is `(opponent_id, opp_level, opp_band, level_factor, band_factor, base)`. It lives in src/core/update_models/resources.py beside the intent.

## 5. Combat sites (kill bonus; ruling 2)
- **resolve_attack, resolve_skill_usage and resolve_multi_attack:** `xp_gain = kill_xp(killer, defender)`, where the killer is the attacker (multi: the first attacker, as today).
  - The classification is still called, for the trace keys (D7) only.
- **AOE primary and splash:** the same `kill_xp`. This fixes the designer's findings (ii) and (iii). The AOE gold `× 5` line is untouched.
- **Every site** appends a FightBlow when damage > 0 and the hit is not REJECTED:
  - resolve_attack, skill and aoe: one blow per victim;
  - multi: one blow per attacker, with its share from the existing per-attacker lists.
- **combat_rewards.py:** `_with_xp` and `xp_multiplier` are removed. `RewardClassification` keeps category, gold_multiplier, gold_eligible and source. The role keys stay (ruling 3), and the allowlist and tests/architecture are untouched.
- **Double credit (ruling 6):**
  - one kill → one KILL_REWARD, to the killer only;
  - fight XP → one FIGHT_XP per closed record per body.
  - The killer gets both, as ruled. A co-attacker or a defender that survives gets fight XP only.
  - The test in test_plan §1.4 pins that no other path pays.
- **The role-keyed level-up gain branch** (evolution.py HERO → AP, else attributes) is not needed for the property grant. Per the ticket it stays, and a follow-up is noted for you to file.

## 6. Docs (AC 5)
- **Bible 01_entity_anatomy §5:** the XP sources are fight XP plus the kill bonus, with the formula and that the values are data.
- **02_combat_laws:** victory outcomes; the kill bonus reads properties.
- **attribute_progression_contract.md:** the XP Gain Sources table is rewritten, with no role rows.
- **parity_ledger/progression.yaml:** update PROG-064/065/066/087, and add a new entry for fight XP (P1, test_path the new tests).
- **intentional_divergences.md:** a new entry, Intentional Gameplay Change, covering:
  - kill XP no longer keyed on role or relation;
  - NONE kills pay;
  - AOE kills follow the same formula;
  - survivors gain fight XP.
- **Digest:** the v6 line in deterministic_execution.md, known_limitations.md and the parity infrastructure and combat_movement yaml where they name v5.
- **docs/performance/phase_inventory.{md,json}:** regenerated with tools/perf/phase_inventory.py. This is generated output; test_perf_inventories_committed_in_sync checks it.

## 7. Tests
test_plan.md has the details. New tests go under tests/unit/progression and tests/unit/engine. The AC 3 scan is in tests/unit/progression (ruling 4), not tests/architecture.

## 8. Order of work
Each gate needs your HOST GO; a run needs its own S9.
1. Data, schema and accessor, then the grant functions and their unit tests.
2. State, updates, the CombatPatch apply, the checkpoint row, digest v6, and the record tests.
3. The phase, the trust kind, the pipeline slot, and the phase tests.
4. The combat sites and the classification.
5. Existing-test expectation edits: ONLY those in §9 A-C, and only after the owner's answer.
6. Docs, parity, divergence, phase inventory and mechanisms binding (your content).
7. Chain, under the template 4cc97adf:
   - mypy_gate, code-health;
   - progression, combat, engine, movement, mechanic_scenarios (the XP files), perf/digest unit tests, content;
   - tests/architecture.
8. AC 6 run (its own S9): one gate world and seed, fix arm only, using an evidence-branch kit. It reports:
   - the share of bodies that took part in a fight, survived and have XP > 0;
   - kills, FIGHT_XP grants, level rises, and wall time per tick against main (a flag only).
9. Close-out and S10.

## 9. Owner asks to bundle (AC 4; each lists test id, line, old → new)
- **A, behaviour:** the investigation §6 A table: 10 lines across test_combat_rewards, test_combat_reward_hardening, test_evolution_xp_reward_value_differential and the real-tick refill file.
- **B, the step 1 record test:** the 5 changes in investigation §6 B, including the `changed` fixture.
- **C, the new field and new files:**
  - the 7 digest and schema pins in investigation §6 C (scheme v5 → v6, a new fixture digest, FIELD_RULES set, the field sentinel);
  - the registry pin `scope_files` 405 → 407 (D2).
- Anything the chain finds beyond these comes back to you as a new ask before any edit.

## 10. Stop conditions
- A red outside §9 is reported, and nothing is edited.
- A gate-world baseline that needs re-recording is a separate ask.
- A design point the code contradicts goes back to you before I continue.

## 11. Revert
- **Data-only partial revert:** `fight_xp_base: 0` turns off fight XP. The kill bonus stays property-based.
- **Full revert:** revert the PR. The checkpoint v6 → v5 is reverted with it. A v6 checkpoint is refused by a v5 build (the schema check), which is the existing behaviour for scheme bumps.
