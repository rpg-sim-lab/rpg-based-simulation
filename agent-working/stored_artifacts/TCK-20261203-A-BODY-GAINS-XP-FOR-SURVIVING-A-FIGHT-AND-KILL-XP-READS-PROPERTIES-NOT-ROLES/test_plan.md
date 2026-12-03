---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES
artifact_type: test_plan
tags: [progression]
---

# Test plan: fight XP for survivors and a property-based kill bonus

- **Values:** the first-guess values in plan §1, and rounding half up (plan D4).
- **Run rules:** the chain runs under template 4cc97adf with a HOST GO; AC 6 runs under its own S9. Nothing runs before rpg-planner's go.

## 1. New tests: the four correctness-bar tests (AC 1)
Files: tests/unit/progression/test_fight_xp_correctness_bar.py and tests/unit/engine/test_fight_record.py.
1. **Level-up at the threshold, with the remainder kept:** a body at 95 points (level 1, threshold 100) closes a fight worth 10. Expected: level 2, points 5.
   - Also a grant landing exactly on 100: level 2, points 0.
   - Through the phase, then resource_transactions, then evolution, on a hand-built state.
2. **Every XP point traced to a grant:** a multi-tick scene with a fight and a kill (refine + apply each tick).
   - The sum of xp_reward over every COMBAT transfer the bodies received equals the sum of their evolution_points gains, plus the thresholds consumed.
   - Each transfer carries an XpGrant whose terms recompute its amount.
3. **Each reward applied exactly once:**
   - a closed record grants once, and the next quiet tick does not grant again;
   - a kill emits one KILL_REWARD;
   - the same blow routed by the phase appears once per side;
   - two merged updates on one body keep both blows (the merge concatenates).
4. **No grant reads a role or kind name (AC 3, ruling 4)** in tests/unit/progression: an AST scan of src/progression/combat_xp.py and FightRecordPhase finds none of:
   - EntityRole, `.role`, `occupation`, `legacy_role` or `faction`;
   - a comparison of `.kind` with a literal;
   - any string literal equal to a species id or a role name.
   - A mutant control (a copy with `EntityRole.HERO` inserted) must be flagged, so the scan is shown to bite.

## 2. New tests: AC 2 and the record lifecycle
- **AC 2:** a survivor with no kill gains fight XP after the quiet window, at 5 × factor. A participant that dies before its fight closes gains none, and its record is cleared.
- **Record:**
  - the model round-trip through to_canonical_dict;
  - opened on the first blow, on both sides;
  - extended (dealt and taken add up);
  - closed on quiet at exactly `fight_quiet_ticks`, and not at -1;
  - closed when every opponent is gone (dead, removed or inactive);
  - cleared on death with no grant;
  - one grant per record.
  - The opponent level and band are copied at the first blow: a later level-up of the opponent does not change the grant.
  - Only the first `fight_xp_max_opponents` opponents count, in first-blow order.
- **Checkpoint:** a CombatComponent pickled without fight_record is filled with None by the FIELD_RULES row. Ruling (b): a body with no open fight has main's canonical dict byte for byte, and the scheme stays flat-sha256-v5.
- **Trust:** a raw-worker FIGHT_XP transfer is stripped.

## 2a. New tests from rpg-designer's review (rulings B1, B2, S2, S3; plan §2a, §3)
- **B1:** with `fight_xp_base: 0`, a closed fight emits no FIGHT_XP transfer and the record is cleared; with `kill_xp_bonus: 0`, a kill emits no KILL_REWARD XP (its xp_reward is 0 and no XP lands). `_round_grant(0)` is 0; a tiny positive sum is 1.
- **B2, one landed blow** (refine on a hand-built state):
  - the attacker's EntityUpdate has `combat is None` and carries the blow in `fight_blows`; the defender carries it too;
  - the pre-apply DirtySet (mark_from_update) has the attacker in neither combat nor strategic from the blow alone, the same as main;
  - the event shapers emit the same events as for the same hit without the carrier (nothing new);
  - FightRecordPatch writes both records; two merged EntityUpdates keep both blows.
- **S2:** a blow on a body whose update sets alive_set False is not routed to it; its record is cleared, with no grant; the attacker's side is recorded.
- **S3:** a body that levels up mid-fight (between the first blow and the close) is paid at its level from the first blow; own_level/own_band round-trip in to_canonical_dict.
- **Slot:** fight_record runs on a tick whose dirty set gates resource_transactions off; `fight_xp_triggers_phase` then runs resource_transactions, and the close's XP lands that tick (and is False for any other phase name, and with no FIGHT_XP).
- **Grant-only tick level-up (designer's check):** a tick where nothing but the close happens: a grant crossing the threshold levels the body that tick with the remainder kept (evolution woken by fight_xp_triggers_phase). No well-rested assertion: nothing on main writes well-rested (rpg-planner's note), so it would only show that evolution ran. The trigger is False for "evolution" with a clear but no XP (a death).
- **Audit limit (ruling (i)):** a fight_record written to a body in no dirty set survives a checkpoint round-trip and is in the digest.
- **Owner ask D:** the golden re-record's diff touches only the fight_record entries and the phase_runs count (checked by diffing the JSON, after the owner's answer).
- **Trust:** a raw worker's fight_blows / fight_record_clear are stripped.

## 3. New tests: kill XP and the formula
- `xp_factor` at the clamps:
  - level 1 vs 5 gives 3.0;
  - 5 vs 1 gives 0.25;
  - small vs large gives 2.25;
  - large vs small gives 0.444…;
  - an undeclared band on either side gives 1.
- Rounding half up (22.5 → 23), and a minimum of 1.
- **Kill sites:**
  - resolve_attack, skill, multi (first attacker only), and AOE primary and splash all pay `kill_xp`;
  - an AOE kill of a NONE-category victim pays (finding ii);
  - an AOE primary target pays by the same rule (finding iii).
- **Gold unchanged:** AOE gold is still level × 5, and resolve_attack still pays no gold.
- **The record follows the data:** test_progression_settings_in_data's rewritten tests (investigation §6 B): a changed kill_xp_bonus, fight_xp_base, quiet window and band weights move the grants.

## 4. Existing tests
- **Changed** (owner asks; plan §9): exactly the rows in investigation §6 A, B and C, with the old and new values listed there. No edit before the owner's answer.
- **Checked and unchanged:** investigation §6 D, with the reason for each, including the XP-refill pair. Its scenes are one tick and no fight close lands in them; A′ goes from (1, 10) to (1, 7), which is still no level-up, and D′ is 102, still level 2.
- **Chain scope** (template 4cc97adf, HOST GO):
  - mypy_gate (summary count line), and code-health;
  - tests/unit/progression, quest, combat, engine, movement and perf;
  - tests/integration/pipeline;
  - the XP files in tests/mechanic_scenarios (value_differential, the real-tick refill, and the other kernel combat scenes);
  - tests/unit/content and integration content;
  - tests/tools/test_phase_inventory.py and test_perf_inventories_committed_in_sync.py;
  - the registry completeness test;
  - tests/architecture.
- **Any red outside §6 A-C is a stop:** I report it, edit nothing, and it becomes a new owner ask.

## 5. AC 6: the works/doesn't signal (its own S9)
- One gate world and seed (crowded_frontier s43, where step 1 saw e30 rise 1 → 2 at t2000), branch arm only, using a kit on evidence/fight-xp-kit.
- It reports:
  - the fighting survivors (bodies with at least one blow dealt or taken and alive at the end) with XP > 0, as a count and a share;
  - FIGHT_XP and KILL_REWARD grants;
  - level rises;
  - the XP spread;
  - wall time per tick against the main arm (a flag only).
- **Pass:** the share is above 0, and every XP point traces to a grant.
- **Information only:** the reach numbers, against the Q2 pace target, for step 3.
- **Revert path:** stated in plan §11.

## 6. New test files (written before any host use; run only under rpg-planner's HOST GO)
- tests/unit/progression/test_combat_xp.py: the data values, power_band, the level and band factors and clamps, half-up rounding with the B1 minimum, kill_xp and fight_xp (snapshot, counted opponents, base 0), and the schema validators.
- tests/unit/progression/test_fight_xp_correctness_bar.py: the AC 3 AST scan of combat_xp.py and fight_record.py, with five mutant controls.
- tests/unit/engine/test_fight_record.py: carriers and merge; routing (B2, S2, no double route); the pre-apply dirty marking; FightRecordPatch (open, snapshot, extend, clear first); the close (quiet window exact, opponents gone, ongoing, dead cleared, base 0); both triggers and the grant-only-tick level-up; one grant per record; the terms recompute the amount; trust; the checkpoint round-trip for a body in no dirty set; old-shape fill; the canonical dict.
- Still to write after the site edits are reviewed: the kill-site tests (test_plan §3: the five sites pay kill_xp, one blow per landed hit, multi one per attacker, AOE gold unchanged) and the event-shaper equality (§2a).
