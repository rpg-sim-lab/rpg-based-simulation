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
- **Phase:** code in the worktree (§8 steps 1-4 and 6); no existing-test edit before the owner's answer; no host use before a HOST GO.

## Changes after rpg-designer's review (drafts/rpg-designer-fightxp-plan-review.md 61615f08; rpg-planner's rulings)
- **B1:** the minimum of 1 applies only when the unrounded sum base × factor is above 0. With `fight_xp_base: 0` a closed fight emits NO FIGHT_XP transfer (the record is only cleared); with `kill_xp_bonus: 0` a kill emits no KILL_REWARD XP. Tested (test_plan §3). D4 amended.
- **B2:** the attacker gets no CombatUpdate. One carrier, a top-level `EntityUpdate.fight_blows` (concatenated in merge like resource_transfers) plus `EntityUpdate.fight_record_clear`, written by its own `FightRecordPatch`; the phase routes each blow to BOTH bodies' carrier. The resolve sites still put the blow on the defender's `CombatUpdate.fight_blows` (it exists there anyway), read only by the phase. D1 amended; the readers are listed in §2a, each with a test.
- **S1:** the Bible text says "alive at the start of the tick its fight closes" (§6). No code change.
- **S2:** no blow is routed to a body whose update sets `alive_set False` this tick (it dies); tested.
- **S3:** `FightRecord.own_level` and `own_band` are copied from the first blow, so the whole grant is "as the fight was". D5 amended. The investigation §6 A values are one-tick kill grants (kill_xp reads both bodies at the blow) and are unaffected.
- **Found while coding, ruled by rpg-planner:** (a) the dirty audit guard exists, in audit mode only: option (i) accepted, stated in §2a and as a known_limitations line citing this ticket, with a checkpoint round-trip test; (b) my move of the phase inside resource_transactions is REVERSED: FightRecordPhase keeps its own ungated run_phase("fight_record"), and the live-signal golden re-record is owner ask D (§9).
- **Found while reversing (b):** resource_transactions is dirty-gated and its dirty set is refreshed only after it, and an unresolved transfer reaches apply as items/gold only (InventoryService.apply_transfer), so a FIGHT_XP on a gated-off tick would clear the record and lose its XP. Fix: `fight_xp_triggers_phase` (§3), the lodging_triggers_phase pattern, so resource_transactions runs on any tick that carries a FIGHT_XP. No grant depends on unrelated dirty state.

## Decisions for rpg-planner (my proposals; each is yours to rule)
- **D1, the blow record (forced by investigation §3; amended by B2):** CombatUpdate.merge keeps only the last hit's attacker. So a new field, `CombatUpdate.fight_blows: Tuple[FightBlow, ...]`, concatenates in merge, and every resolve site appends one FightBlow per landed blow to the DEFENDER's CombatUpdate.
  - The phase routes each blow to both bodies' top-level `EntityUpdate.fight_blows`; `FightRecordPatch` (its own patch, after CombatPatch in extract_patches) writes the record from that one carrier. CombatPatch does not read fight_blows, and the attacker gets no CombatUpdate.
- **D2, files:** two new src files.
  - `src/progression/combat_xp.py`: the pure grant functions, which the AC 3 scan reads.
  - `src/engine/pipeline_phases/fight_record.py`: `FightRecordPhase`.
  - This moves the mechanism-registry pin `scope_files` 405 → 407. That is an owner ask (§9 C). FightRecordPhase is a wider-tier candidate, so it needs an `implemented_by` binding, which is your call in mechanisms.yaml. My proposal: the `evolution` entry, or a new `fight_xp` mechanism.
  - Alternative with no pin change: put the functions in src/progression/leveling.py and the phase in src/engine/pipeline.py. I recommend the new files.
- **D3, the grant terms:** a typed `XpGrant` record (kind FIGHT or KILL, and the terms per opponent) on a new field `ResourceTransferIntent.xp_grant`. It is what makes "every XP point traced" testable. Intents are never checkpointed (investigation R4), so there is no digest change from it.
- **D4, rounding:** half up, `floor(x + 0.5)`, once per grant, with a minimum of 1 when the unrounded sum (base × factor) is above 0 (B1): a base of 0 gives 0 and no transfer. The designer wrote `int(round())`, which is half-to-even (22.5 → 22). I propose half up so 22.5 → 23 reads as expected. The values in investigation §6 use half up.
- **D5, own level and band (amended by S3):** copied at the first blow into `FightRecord.own_level`/`own_band`, like each opponent's level and band (designer §1), so the whole fight grant is "as the fight was". The kill bonus reads both bodies at the killing blow.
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
  - `FightRecord(opponents: Tuple[FightOpponent, ...], started_tick: int, last_blow_tick: int, own_level: int, own_band: Optional[str])` (S3);
  - `CombatComponent.fight_record: Optional[FightRecord] = None`, appended after `_canonical_cache` (checkpoint rule);
  - to_canonical_dict gains `"fight_record"`: None, or opponents as a list of dicts plus the two ticks.
- **src/core/update_models/combat.py:**
  - `FightBlow(attacker_id, defender_id, damage, tick, attacker_level, attacker_band, defender_level, defender_band)`, frozen;
  - `CombatUpdate.fight_blows: Tuple[FightBlow, ...] = ()`, concatenated in merge, counted in is_noop; the resolve sites' output, read only by the phase.
- **src/core/updates.py, EntityUpdate (B2):** `fight_blows: Tuple[FightBlow, ...] = ()` concatenated in merge, and `fight_record_clear: bool = False` OR in merge; both counted in is_noop; both stripped from raw workers in trust.py.
- **src/engine/patches.py, FightRecordPatch.apply** (built by extract_patches right after CombatPatch, reading the staged combat component):
  - `fight_record_clear` is applied first.
  - Then, for each blow where the entity is the defender: opponent = the attacker, `taken += damage`.
  - Where the entity is the attacker: opponent = the defender, `dealt += damage`.
  - A new opponent is appended with the level and band from the blow. When the record opens, `started_tick` and this body's `own_level`/`own_band` come from that blow; `last_blow_tick = max(…, blow.tick)`.

## 2a. Readers of "this body has a CombatUpdate" (B2; each stays as on main for the attacker, each with a test)
- **dirty.py mark_from_update (:181, :355):** keyed on `e_upd.combat`; the attacker has none, and the new fields are not read, so its combat and strategic marking for one landed blow is the same as main. Test: the pre-apply DirtySet for one blow equals main's shape (attacker in neither set from the blow alone).
- **Apply-time DirtySet (apply_plan.py:404-415):** tags `combat` when `changes["combat"]` is written. On main the attacker's readiness cost already writes it on an attack tick, so this is not new on a blow tick; a quiet-window close writes it on a tick with no attack. It feeds only the API read-model cache invalidation (read_model_cache.py) and the audit collector.
- **The audit guard (ruled: option (i), accepted):** `AuthoritativeState.validate_dirty_set` (state.py) raises DirtySetLeakError for an entity that changed but is not in the PRE-apply set. An attacker whose only change is fight_record is not in it, so `audit_dirty_set` would flag it, as it would a readiness-only change on main. The flag is off by default (only tests/perf/test_dirty_set_integrity.py sets it, with hand-built updates). Digest and checkpoint read no dirty set. Stated as a limits line in docs/engine/known_limitations.md citing this ticket. Test: a fight_record written to a body that is in no dirty set survives a checkpoint round-trip and is in the digest.
- **apply.py:383 hostile cache:** reads `u.combat is not None`; untouched for the attacker. Test: one blow leaves the attacker's update with `combat is None`.
- **event_shapers.py:199+:** the `combat_upd is not None` path does not run for the attacker. Test: one blow's events equal main's (no new event).
- **actor_validity.py:90:** runs before the phase; reads `combat is not None`; untouched.
- **The grant tick:** the FIGHT_XP transfer marks the body inventory + strategic at the refresh after resource_transactions, as a KILL_REWARD does on main. That is the grant itself, not a blow.
- **Checkpoint:**
  - a FIELD_RULES row `FieldRule("fight_record", _combats, "fight_record", fill=None-lambda, ruling=…, record="CombatComponent")`, with a `_combats` iterator;
  - **Ruling (b), the pregnancy precedent (#1019, 6331ff211 left checkpoint.py alone):** `fight_record` is in to_canonical_dict only when set, so a body with no open fight hashes exactly as on main and PROOF_DIGEST_SCHEME stays "flat-sha256-v5". A state holding an open fight cannot exist on main, so no cross-version digest is ambiguous and no scheme name change is needed (the v4/v5 bumps added a key to every body; this adds none).
- **Lifecycle:**
  - opened at the first blow;
  - extended by each blow;
  - closed by the phase (§3) with a grant and a clear;
  - cleared with no grant when the body is dead;
  - no other writer.

## 3. The phase: FightRecordPhase.resolve(state, update)
**Slot (rpg-planner's ruling):** its own `run_phase("fight_record")`, just before `resource_transactions`, after `paid_information`, every tick with no flag. "fight_record" is not in PhaseDependencyGraph.PHASES, so it is never dirty-gated: it runs every tick, also on a tick whose dirty state gates resource_transactions off. The new run_phase changes the live-signal golden (owner ask D, §9).
- **resource_transactions trigger:** `fight_xp_triggers_phase(phase_name, update)` (in fight_record.py, wired into PhaseDependencyGraph 3c beside lodging_triggers_phase/rise_triggers_phase) runs resource_transactions on any tick whose update carries a FIGHT_XP transfer. Without it, a close on a tick with no inventory/strategic dirt would reach apply unresolved and lose its XP. Test: a close on such a tick lands its XP the same tick.
- **evolution trigger (designer's last check, rpg-planner's go):** evolution is gated on {biological, combat, attributes, inventory} (phase_graph.py:57) and acts only on bodies in the tick's update (evolution.py). After resolution the transfer is cleared (economy.py, RPG-ECON-501) and the grantee holds only an IdentityUpdate (identity-dirty), so on a grant-only tick the points would land through IdentityPatch with no level rise and without the well-rested ×1.5 (inspected). `fight_xp_triggers_phase` also returns True for "evolution" when an update has `fight_record_clear` and a positive `identity.evolution_points_delta`: both typed, set together only by a close that paid XP. Test: on a grant-only tick a grant crossing the threshold levels the body that tick.
1. **Route blows:** for each entity update whose CombatUpdate has a blow with `defender_id == entity_id`, append the blow to BOTH bodies' `EntityUpdate.fight_blows` (B2), except a body whose update sets `alive_set False` this tick (S2).
   - Only defender-side blows are read, so no blow is routed twice.
   - A missing update is created.
2. **Close fights:** for each body in tick-start state with `combat.fight_record` set, in id order:
   - **dead**: not alive at tick start, or `alive_set is False` in this tick's update. It gets `fight_record_clear`, with no grant (AC 2).
   - **ongoing**: a blow involving it in this tick's update. It is skipped.
   - **ended**: `tick - last_blow_tick >= fight_quiet_ticks`, or every opponent is gone (not in state, not alive, or lifecycle inactive). It gets `fight_record_clear` plus a `ResourceTransferIntent`:
     - `source_id = f"fight:{id}:{started_tick}"`, `source_kind="COMBAT"`, `transfer_kind="FIGHT_XP"`, `is_group_required=False`;
     - `xp_reward = fight_xp(record, settings).amount`, from the record's snapshot only (S3);
     - `xp_grant` = the terms;
     - no transfer when the amount is 0 (B1); the clear still lands.
   - The grant and the clear sit in one update, so it is applied once.
3. **The transfer** then goes resource_transactions → IdentityUpdate → evolution, the same path as a kill (investigation §1).
- **trust.py:** "FIGHT_XP" is added to blocked_transfer_kinds, and a raw worker's `fight_blows`/`fight_record_clear` are stripped.
- **"Survives" (S1):** alive and active at the start of the tick its fight closes; a starvation or old-age death decided later in that tick (lifecycle, after this phase) is not seen.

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
- **Bible 01_entity_anatomy §5:** the XP sources are fight XP plus the kill bonus, with the formula and that the values are data; "survives" is "alive at the start of the tick its fight closes" (S1).
- **02_combat_laws:** victory outcomes; the kill bonus reads properties.
- **attribute_progression_contract.md:** the XP Gain Sources table is rewritten, with no role rows.
- **parity_ledger/progression.yaml:** update PROG-064/065/066/087, and add a new entry for fight XP (P1, test_path the new tests).
- **intentional_divergences.md:** a new entry, Intentional Gameplay Change, covering:
  - kill XP no longer keyed on role or relation;
  - NONE kills pay;
  - AOE kills follow the same formula;
  - survivors gain fight XP.
- **Digest:** no scheme change (ruling (b)); divergence 2.260 says the record is hashed only when a fight is open.
- **docs/performance/phase_inventory.{md,json}:** regenerated with tools/perf/phase_inventory.py in step 6; it gains a fight_record row. Generated output; test_perf_inventories_committed_in_sync checks it.
- **known_limitations.md:** a limits line citing this ticket: an attacker whose only change is fight_record is not in the pre-apply dirty set, so `audit_dirty_set` would flag it, as it would a readiness-only change.
- **intentional_divergences.md:** the live-signal golden re-record (owner ask D) follows the precedent at :3320, with a Disclosed line.

## 7. Tests
test_plan.md has the details. New tests go under tests/unit/progression and tests/unit/engine. The AC 3 scan is in tests/unit/progression (ruling 4), not tests/architecture.

## 8. Order of work
Each gate needs your HOST GO; a run needs its own S9.
1. Data, schema and accessor, then the grant functions and their unit tests.
2. State, updates, FightRecordPatch, the checkpoint row, the None-omitted canonical key, and the record tests.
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
  - the digest and schema pins in investigation §6 C that the read-only run shows actually moving under ruling (b) (expected: the FIELD_RULES set and the field sentinel only; rpg-planner shrinks the ask to what moves);
  - the registry pin `scope_files` 405 → 407 (D2).
- **D, the live-signal golden:** tests/unit/kernel/golden/live_signals_v1.json, regenerated by its own GOLDEN_RECORD mechanism for the added fight_record phase only. Its diff must touch only the new fight_record entries and the phase_runs count; anything more is a stop. Disclosed in intentional_divergences.md (precedent :3320).
- Anything the chain finds beyond these comes back to you as a new ask before any edit.

## 10. Stop conditions
- A red outside §9 is reported, and nothing is edited.
- A gate-world baseline that needs re-recording is a separate ask.
- A design point the code contradicts goes back to you before I continue.

## 11. Revert
- **Data-only partial revert:** `fight_xp_base: 0` turns off fight XP: closed fights emit no transfer (B1). `kill_xp_bonus: 0` turns off the kill bonus the same way. Records still open and close (digest-visible, no XP).
- **Full revert:** revert the PR. The digest scheme is unchanged (ruling (b)); a checkpoint written by this build carries the CombatComponent field, and the FIELD_RULES row fills it with None when read by a build that has the row.
