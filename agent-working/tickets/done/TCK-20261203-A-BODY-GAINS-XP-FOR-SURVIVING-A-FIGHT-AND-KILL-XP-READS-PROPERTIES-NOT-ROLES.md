---
status: historical
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES
phase: done
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Title
A body gains XP for surviving a fight, and kill XP reads properties, not roles

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Levelling step 2 of 3. Owner Q1 A "fight + kill XP", #1045 7367991071. Starts after TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA merges. Filed by rpg-planner.

## Scope
- **Fight XP:** a body that takes part in a fight and survives gains XP scaled by the opponent's level against its own. The amounts and the scaling live in the step 1 record. Each grant is applied once per fight and goes through the authoritative reward path (source_kind COMBAT) with a traceable grant record.
- **Kill XP** stays as a bonus on top. The role-keyed multiplier (MONSTER 10 / HERO 20 / other 0) and the hard-coded ×10 sites are replaced by one grant that reads properties of the bodies (level, and whatever property the plan names), never a role or kind name.
- The role-keyed level-up gain branch (evolution.py HERO → AP, else → attributes) is reported in the plan. Replacing it is in scope only if the plan shows it is needed for property-based grants; otherwise it becomes a follow-up ticket.
- **Correctness bar (owner Q3), as hard tests:**
  - level-up at the threshold, with the remainder kept;
  - every XP point traced to a grant;
  - each reward applied exactly once;
  - no grant reads a role or kind name.

## Out of Scope
- Pace tuning (step 3). Values start from a plan-stated first guess, and reach numbers are information only.
- Work, hunting and training XP (owner chose A, not C).
- The caps, chaining and the well-rested ×1.5 (parity triage).

## Acceptance Criteria
1. The four correctness-bar tests pass.
2. A test shows a survivor with no kill gains fight XP, and a dead participant gains none.
3. No grant code reads EntityRole or a kind name. An architecture-style check or test pins this.
4. Expectation changes in existing tests are listed one by one in the PR. Each is an owner ask through rpg-planner before it lands.
5. Bible chapter 01, attribute_progression_contract and progression.yaml are updated in the same change, and the divergence is recorded in intentional_divergences.md (Intentional Gameplay Change).
6. A works/doesn't signal: on a gate-world run under its own S9, the share of fighting survivors with XP > 0 is reported, along with the revert path.

## Related Tickets
Parent TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS; step 1 above; step 3 TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS.

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/02_combat_laws.md (victory outcomes); docs/mechanics/attribute_progression_contract.md; docs/parity_ledger/progression.yaml; docs/guidelines/intentional_divergences.md.

## Related Stored Artifacts
levelling_pace_owner_ask.md 3824a998; designer draft e3f3b1a7; trace v3 result fd37d669.

## Related Code Areas
src/engine/combat.py (the grant sites :197, :284, :380, :472, :537); src/engine/combat_rewards.py; src/engine/evolution.py; src/progression/leveling.py.

## Assumptions / Open Questions
- "Takes part in a fight" needs a definition from the plan: dealt or took a blow in an engagement that ended. rpg-designer reviews the definition before code.

## Durable state, lifecycle and clocks
A per-fight participation record may be needed. If so, it gets a typed model, a lifecycle that ends at the grant, and tests (Durable State Rule).

## Problem
XP comes only from kills, so about 3 in 4 bodies never gain any, and the kill grant reads a role class.

## Approach
Fight XP for survivors plus a property-based kill bonus, with values from data.

## Revert Path
Set the fight-XP amounts in data to 0 to restore kill-only behaviour (except for the role → property change), or revert the PR.

## Implementation Notes

## Test Summary
All runs: template 4cc97adf rules, each under rpg-planner's HOST GO; kits only on evidence/fight-xp-kit, each under the lead's S9 on #1045.

**New tests (executed, green):** tests/unit/progression/test_combat_xp.py, tests/unit/progression/test_fight_xp_correctness_bar.py (AST scan + 5 mutants),
tests/unit/engine/test_fight_record.py (incl. the event-shaper and plateau-kept tests, rpg-planner ruling ii), tests/unit/combat/test_kill_xp_sites.py,
tests/unit/social/test_contract_lifecycle_phase7.py::test_reaping_an_expired_recruitment_offer_keeps_the_tick_s_identity_update (red on ae7de1eff, green on 6f2c33c16).

**Changed pins, goldens, fixtures and ceilings, each with its approval (applied only where a run showed the line move):**
- A (owner #1045 7373111350): test_combat_rewards L22, L31, L41, L120, L128 (xp_multiplier asserts removed); test_combat_reward_hardening L52, L64 50 -> 30;
  test_evolution_xp_reward_value_differential L131 10 -> 23, L148 50 -> 68, L152 ratio -> "> baseline", renamed ..._up_to_the_clamp;
  test_xp_without_a_level_does_not_refill_through_the_real_tick L36 (1, 10) -> (1, 7).
- B (7373111350): test_progression_settings_in_data: the `changed` fixture, L78-79, the L102-104 schema rows, "the reward classification follows the record" ->
  "the kill bonus follows the record", the kill-transfer test keeps 39 (one comment line).
- C (7373111350): test_checkpoint_group_fields FIELD_RULES set + "fight_record"; test_species_base_stats_preserved sentinel + fight_record;
  test_mechanism_registry_completeness_check scope_files 405 -> 407.
- Scope 408 (owner 7373276507): scope_files 407 -> 408 (src/core/fight.py, bound under `evolution`; unbound_files stays 277).
- D (7373111350): tests/unit/kernel/golden/live_signals_v1.json via GOLDEN_RECORD; diff only metrics.phase_runs and the new metrics.run_fight_record
  (62 leaves over 31 rows); divergence 2.260 Disclosed (3).
- E1 (owner 7374417532): test_rpg_core_recovery L40 `>= 10` -> `== 7`. E2: test_same_tick_kill_survives_victim_action L65, L73 10 -> 23.
- E3 (7374417532; S9 7374486115): tests/fixtures/event_extractor_characterization/kernel_runs.jsonl, the lifecycle_full_coverage_world:42 rows only, through
  the fixture's own run_kernel_scenario (evidence kit extractor_fixture_one_world_regen.py bd05d610778a45dd89926c2cc1a8768b1da47af0365f9d964d5e24fb432c65d7).
  Exactly 9 outputs moved (calls 170, 192, 193 x all_off_light, all_off_normal, off_ENABLE_PUSH_EVENT_SHAPERS_PHASE2); other world untouched; git diff 3+/3-
  (file lines 171, 193, 194); committed file sha256 ddec25fe30fe66248d6708adc4fe8f0d9594a93c919b58cd8090ff8bbca19e04. Field diff (all 200 calls, main vs branch,
  d814dd7c1ea43b3c50235e75f85c78328e3b8733f741a68dcea9abc0117bdfb3): 192 xp_granted 10 -> 7; 170 and 193 a plateau event replaced by a fight-XP grant of 3
  (ruled XP-derived, 7374329938).
- F (7374417532): codebase/baselines/code_health_exceptions.jsonl, 11 rows raised to exactly the measured value, no headroom, each with its retiring ticket
  (patches.py PLC0415 26, extract_patches 64, CombatUpdate.merge 31, EntityUpdate.is_noop 103, EntityUpdate.merge 67, ProgressionShaper.shape 45,
  state.py module 1605, AuthoritativeApplyPipeline class 538, refine 431, TrustBoundaryPhase.strip 163, event_shapers.py module 2016).
- Reaper (owner 7376151015): new test above; no existing expectation changed.

**Approved but not applied (the lines did not move):** A's test_classification_is_frozen_dataclass L59; C's five digest pins (test_proof_digest_contract,
test_hash_scheduler, test_proof_digest_populated_parity, test_long_run_record, test_canonical_digest_equals_reference), FIXTURE_DIGEST_V6 and the migration
test: fight_record is hashed only when set (the pregnancy precedent), so the scheme stays flat-sha256-v5.

**AC 6, the works/doesn't signal (crowded_frontier s43, 5000 ticks, main 078210b4b vs branch; kit evidence c7ef368c39884757dda4af073a574abb92b2d6fa):**
- First run on 27931953c (S9 7374539827): **FAIL**. Share 1.0 (main 0.8), 147 FIGHT_XP grants, but 4 grants untraced (main 0, kit valid).
- Cause (diagnostic, S9 7374836494; lead 7374965796): all 4 were FIGHT_XP closes whose identity delta survived evolution and was then replaced by
  ContractService.reap_expired_offers (src/systems/social_systems/contracts.py), which REPLACED the tick's identity update with a cooldown-only one when it
  reaped an expired RECRUITMENT offer. Pre-existing on main since #828 (kill and quest XP were exposed too).
- Fix (owner 7376151015): merge the cooldown with IdentityUpdate.merge; red-first test; divergence 2.261 (Bug Fix); SOC-253 evidence.
- Rerun on b0b6e310 (S9 7376240550): **PASS** (compare.out 53d8d1d517d19a30ee6bc11249038fead281d98327e7e949ad0e72a9e9bd0ab5): untraced 0 on both arms,
  fighting survivors with XP 8 of 8 (main 4 of 5), FIGHT_XP 147 grants / 1003 XP, KILL_REWARD 30 / 288 (main 31 / 320), level rises 3 (main 1).
- **Flag (no engine optimisation now):** wall time per tick x1.22 (0.0518 vs 0.0424 s mean; x1.14 in the first run; main's own mean moved 0.0455 -> 0.0424
  between the two runs, so host noise is several percent).
- **For step 3 (pace, information only):** 3 level rises in 5000 ticks on this world, all 1 -> 2; fighting-survivor XP median 77.5, max 251.

**Final chain on b0b6e310549c2dc7ccfb1ee6e3810d08f40eab02 (executed; chain_fightxp_final.sh 52ba677eaaaf9da542f92fd05c5e4294fe52e55ac90786c7c9a0cf46f790c94c): ALL GREEN.**
mypy_gate 0 new errors; code-health OK (0 new or worse rows of this ticket; the 5 report-only jscpd rows are on main too); registry 14, progression+quest 306,
combat 183, engine 1814 (3 skipped), movement+perf 641, kernel+observability 1405 (1 skipped), integration/pipeline 82, the 11 combat/XP mechanic scenes 40
(1 xfailed), content 479, social+cooperation 375, inventory tools 34, architecture 262 passed; no failure in any group.

## Files Changed
- **src (new):** src/core/fight.py (FightOpponent, FightRecord), src/engine/pipeline_phases/fight_record.py (FightRecordPhase, FightRecordPatch,
  fight_xp_triggers_phase), src/progression/combat_xp.py (power_band, kill_xp, fight_xp).
- **src (changed):** src/core/state.py (CombatComponent.fight_record, hashed only when set), src/core/updates.py and src/core/update_models/{combat,resources}.py
  (FightBlow, EntityUpdate.fight_blows/fight_record_clear, XpGrant/XpGrantTerm), src/engine/combat.py (FightBlow at each resolve site, kill_xp transfer),
  src/engine/combat_rewards.py (no XP multiplier), src/engine/patches.py (FightRecordPatch after CombatPatch), src/engine/pipeline.py (run_phase "fight_record"),
  src/engine/phase_graph.py (fight_xp_triggers_phase), src/engine/pipeline_phases/trust.py (FIGHT_XP blocked; fight fields stripped), src/engine/checkpoint_fields.py
  (FIELD_RULES row), src/engine/access_audit/declarations.py (fight_record row), src/observability/event_shapers.py (plateau skip of bookkeeping-only updates),
  src/content/{schema,progression_settings}.py (the new keys), src/systems/social_systems/contracts.py (the reaper merges its cooldown).
- **data:** data/content/progression/progression_settings.yaml (fight_xp_base, fight_quiet_ticks, fight_xp_max_opponents, kill_xp_bonus, level and band factors).
- **docs and registries:** docs/mechanics/01_entity_anatomy.md §5, 02_combat_laws.md §4, attribute_progression_contract.md; docs/guidelines/intentional_divergences.md
  2.260 and 2.261; docs/parity_ledger/progression.yaml (PROG-064 rewritten, notes on 065/066/087, new PROG-139) and social_narrative.yaml (SOC-253);
  docs/engine/known_limitations.md (dirty-audit line); docs/performance/phase_inventory.json; registries/mechanisms.yaml (`evolution`);
  codebase/baselines/code_health_exceptions.jsonl (F).
- **tests:** the new and changed tests, golden and fixture listed in the Test Summary.

## Completion Summary
A body now gains XP for a fight it took part in and survived (FIGHT_XP, when its fight closes after `fight_quiet_ticks` with no blow or when every opponent
is gone), and kill XP is a bonus read from level and species power band, never a role (AC 1-4). Every number is data; a base of 0 is the data-only revert.
The record is typed durable state (CombatComponent.fight_record, hashed only while a fight is open, so the proof digest scheme stays flat-sha256-v5).
AC 6 found and this ticket fixed a pre-existing loss: the expired-offer reaper replaced a body's identity update, dropping that tick's XP (owner 7376151015,
divergence 2.261); after the fix AC 6 passes with every XP point traced on both arms. Known flags: wall time per tick x1.22 against main on crowded_frontier
s43 (flag only); 11 code-health ceilings raised to exact values with retiring tickets (owner 7374417532 F). Follow-ups held by rpg-planner: the multi-attack
trace keys read the last attacker; the extractor plateau ignores the previous tick's kill XP (pre-existing, filed); step 3 tunes the values.
