---
status: active
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES
phase: open
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Title
A body gains XP for surviving a fight, and kill XP reads properties, not roles

## Status
INPROGRESS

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
Draft while AC 6 and the final chain are pending (each run's numbers are added when it is reported).

**New tests (executed, green on 77e176740 / cd798834c):** tests/unit/progression/test_combat_xp.py, tests/unit/progression/test_fight_xp_correctness_bar.py (AST scan + 5 mutants),
tests/unit/engine/test_fight_record.py (incl. the event-shaper and plateau-kept tests, rpg-planner ruling ii), tests/unit/combat/test_kill_xp_sites.py.

**Existing expectations changed, each with its approval (applied only where the run showed the line move):**
- A (owner #1045 7373111350): test_combat_rewards L22, L31, L41, L120, L128 (xp_multiplier asserts removed); test_combat_reward_hardening L52, L64 50 -> 30;
  test_evolution_xp_reward_value_differential L131 10 -> 23, L148 50 -> 68, L152 ratio -> "> baseline", the test renamed ..._up_to_the_clamp;
  test_xp_without_a_level_does_not_refill_through_the_real_tick L36 (1, 10) -> (1, 7).
- B (7373111350): test_progression_settings_in_data: the `changed` fixture, L78-79, the L102-104 schema rows, "the reward classification follows the record" ->
  "the kill bonus follows the record", the kill-transfer test keeps 39 (one comment line).
- C (7373111350): test_checkpoint_group_fields FIELD_RULES set + "fight_record"; test_species_base_stats_preserved sentinel + fight_record;
  test_mechanism_registry_completeness_check scope_files 405 -> 407 (C) -> 408 (owner 7373276507, src/core/fight.py).
- D (7373111350): tests/unit/kernel/golden/live_signals_v1.json regenerated by GOLDEN_RECORD; diff only metrics.phase_runs and the new metrics.run_fight_record.
- E1 (owner 7374417532): test_rpg_core_recovery L40 `>= 10` -> `== 7`. E2: test_same_tick_kill_survives_victim_action L65, L73 10 -> 23.
- E3 (7374417532; S9 7374486115): tests/fixtures/event_extractor_characterization/kernel_runs.jsonl, the lifecycle_full_coverage_world:42 rows only;
  exactly 9 outputs moved (calls 170, 192, 193 x 3 configs), field diff d814dd7c1ea43b3c50235e75f85c78328e3b8733f741a68dcea9abc0117bdfb3.
- F (7374417532): codebase/baselines/code_health_exceptions.jsonl, 11 ceilings raised to exactly the measured values (list in commit f365f2dc).

**Approved but not applied (the lines did not move):** A's test_classification_is_frozen_dataclass L59; C's five digest pins (test_proof_digest_contract,
test_hash_scheduler, test_proof_digest_populated_parity, test_long_run_record, test_canonical_digest_equals_reference), FIXTURE_DIGEST_V6 and the migration test,
because fight_record is hashed only when set (the pregnancy precedent) and the scheme stays flat-sha256-v5.

**Runs (executed, template 4cc97adf, HOST GO each):** 79f7b6317 (first), c47549768 (read-only A/B + golden), a5bdd12e3 (full chain: stop, 3 src defects + E1-E3),
cd798834c (full rerun + E3 check), the E3 all-calls check, the E3 regen. AC 6 and the final chain: pending.

## Files Changed

## Completion Summary
