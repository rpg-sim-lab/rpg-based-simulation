---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED

## Title
The engagement phase gives "engage" verdicts toward bodies nobody may attack (town_council and wild_beast_pack)

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 3; src 0-60; layers 2

## Request Summary
Premise as corrected from the counts (rpg-planner ruling, 2026-12-14). Source: captures /mnt/data2/rpg-measure/combat-trace/1214-134525 (sandbox_world and unit_faction_tension, seed 42, k1..k7, before f2c89cdaf and after 5f3a0d0f1); counts count_pairs.out sha ef347268 (count_pairs.py 29a0a7b3).

Executed (28 runs):
- town_council and wild_beast_pack (5 wolves) damage each other 0 times in every run.
- "engage" verdicts per run: town to wolf 3948-4872 before, about 2400-2500 after; wolf to town 700-971 on both sides.
- Adjacent pair-ticks at melee range (manhattan <= 1): 20-22 before, 1 after.
- REJECTED combat rows: 23-34 before, 2 after; every one is on a body that moved that tick with the other faction adjacent the tick before.

Inspected:
- The REJECTED rows are refused opportunity attacks on a body stepping away, not the pair's own attacks: `resolve_multi_attack` writes TARGET_INVALID and no attacker id when no engager is legal (`engine/combat.py`, caller `engine/movement.py`). The per-attacker reason is discarded; by elimination FRIENDLY_FIRE_ILLEGAL.
- No blows is intended: with a wild creature on either side the faction verdict is dropped (`engine/hostility.py`, decision 47).
- Defect: `CombatEngagementPhase` picked candidates by faction alone, the nearest only, so it gave verdicts toward bodies nobody may attack and a wolf could hide a real enemy.

## Scope
1. From the kept captures: count engage decisions, adjacency pair-ticks and REJECTED updates per pair and the rejection reason, if recorded. A new capture of the reason needs its own host ask.
2. Read the engagement decision's hostility test and the legality or apply-path check side by side (file:line).
3. Classify: a defect (one predicate for both, with a test) or intended (record why, Bible chapter 02).

## Out of Scope
- Combat balance.
- TCK-20261107-A-COMBAT-ENGAGE-PROJECT-TARGETS-A-BODY-TACTICAL-NEVER-SEES-AS-HOSTILE (strategic vs tactical hostility; related, separate).

## Acceptance Criteria
- The rejection reason is named with counts.
- Either a fix with a reproducing test and a SimQ anchor sample re-measure on the affected keys, or a recorded intended-behaviour line in docs/mechanics/02_combat_laws.md.

## Related Tickets
- TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE (found it)
- TCK-20261107-A-COMBAT-ENGAGE-PROJECT-TARGETS-A-BODY-TACTICAL-NEVER-SEES-AS-HOSTILE
- TCK-20261006-WILD-BEAST-PACK-LEGALITY-IS-ONE-WAY-HERO-CAN-ATTACK-IT-IT-CANNOT-ATTACK-HERO

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/guidelines/intentional_divergences.md (DEV-016)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/combat-trace/ (captures and analysis outputs)

## Related Code Areas
- src/domains/combat_engagement/
- src/engine/legality.py

## Assumptions / Open Questions
- Assumes the REJECTED status in the capture is the apply path's rejection, not the spy's reading.

## Durable state, lifecycle and clocks
N/A for counts; a fix keeps legality on the authoritative apply path.

## Problem
Two hostile groups keep choosing to fight and meet, but no blow lands.

## Approach
Counts and a side-by-side code read first, then fix or document.

## Revert Path
A fix reverts as one commit; a finding is doc-only.

## Implementation Notes
- Ruling (rpg-planner, 2026-12-14): option (b). `_select_candidate` judges with `engine/hostility.relation`; attack relations first, else the nearest WARY/THREATENING body for risk belief and opponent memory only.
- A wild pair with a recent hit counts as an attack target: legality permits it and `relation()` alone does not.
- Flag, not this ticket: the `ActionIntent` the phase gets from `PostureIntentResolver` is discarded, so "engage" causes no action by itself. Cognition-milestone material (owner: every action comes from the brain).
- check_v2 (head e19c266a4 vs main e84069e81): 5 red, ruff and code health red, mypy green. rpg-planner rulings:
  - Hungry-predator unit test: the prey is a goblin. Wolf power and human danger are both `medium`, so a hungry wolf appraises a human as WARY, never prey, and gets no posture toward humans without a recent hit. Content balance, not this ticket (rpg-planner passes it to rpg-designer).
  - Phase integration test: the fixture moves to daytime, assertions unchanged; a night case pins that an unperceived hostile gets no posture.
  - Access audit: `combat_engagement` static reads {entities, tick} -> {entities, tick, world_time} (`is_night`). Pin ruled by rpg-planner, owner #1045 7580614369.
  - Hunting kill-to-meal strict XPASS: the xfail marker stays until a head/main per-tick trace shows the cause.
  - `test_defeat_deaths_are_recorded_in_unscripted_corpus_play` fails the same way on main; rpg-planner takes it to the lead.
- Restaged the strict xfail `test_a_kill_leads_to_the_meal_at_the_same_hunger_the_hunt_starts_at` (prey starts adjacent; marker and assertion unchanged): restaged; XPASS on e19c266a4 was chance, q14 trace_red3 first diff t=1 goblin path. Head kill t=22, meat gone t=36; main kill t=8, meat gone t=56. The goblin starts its walk 3 ticks earlier with the fix (inferred: its combat_risk belief about the WARY wolf), a visible behaviour change of the fix. Ruled by rpg-planner.
- Fresh-eyes review (inspected, not run): a wild creature that had just hit the actor took the posture by distance from a real enemy that tactical fights. Fixed (rpg-planner accepted): `relation()` targets first, the recent-hit pair only when there is none. Cost and the cognition flag are in 2.269.
- check_v3 stopped before any step (disk under 3G); own run copies deleted under S13, outputs kept.
- check_v4: the predator unit case still read WARY because a hand-built wolf has no common knowledge (it assumes `medium` danger); the fixture now seeds it as a compiled world does, expectation unchanged.
- Hunting test (owner decision #1093 7696934760 (correction 7696977426: main had the mark strict=True), a gate loosening): main's staging (prey at distance 4) and assertion, marker now `xfail(strict=False)`, reason "timing-dependent: reproduces only when another project is appraised between kill and meal". No commit here fixed the defect: it xfails on main e84069e81, XPASSed on e19c266a4 by timing (q14), and the adjacent-prey restage passed on both trees because it does not reach the walk-off. TCK-20261116 stays open; the mark comes off when it lands.
- check_v4 perf (one sample each): `CombatEngagementPhase`, 100 entities, 69.1 ms main vs 169.7 ms head. Flag only.
- Owner decision #1093 7702541342 ("Trace first, ~1h"): merge readiness of PR #1133 is held until one attribution run traces the three SimQ grade drops to the appraisal change or finds a defect.
- CI on 286df05dc broke import contract "Registry layer order". The domain layer sits below the engine (`codebase/structure/importlinter.toml`), so the selector lives in `src/engine/engagement_candidates.py` and `pipeline.py` injects it into `CombatEngagementPhase.apply` (rpg-planner ruling; no `ignore_imports` row added). Behaviour unchanged.
- Attribution run q20 (kit attribution_v1.sh, head 286df05dc vs base 739952240) reproduced the q15 pillar counts. rpg-planner accepted: the three drops are expected (base gave postures on unperceived bodies; the divergence drop is a reshuffle whose link is not proven). Possible pre-existing movement defect seen (pair jitters diagonally, never adjacent); the lead takes it to the owner (7702541342).
- Latent defect found by that trace and fixed here (rpg-planner): the old `last_combat_posture`/target stayed on an actor with no attack target. The phase now clears it.
- Owner decision #1093 7703729734 ("Check (c) on main first"): kit jitter_v2.sh asks whether the diagonal no-hit jitter seen in urban s42 200t already happens on main.
- Pin: mechanism-registry `scope_files` 419 -> 420 for the new engine module (rpg-planner, owner #1045 7580614369); the module is bound under `combat_engagement`.
- Owner decision #1093 7704607923 ("fix in this PR") rested on a wrong premise (that the new selector counts a diagonal neighbour as adjacent). Correction and decision #1093 7705100833 ("Merge #1133, then P1"): no movement fix here. The diagonal jitter is pre-existing code on main: earlier q24 (urban_political s42 200t, three head-only pairs, 0 hits), q27 (two-body repro, main = head) and q28 (spy, t10-60): one held ENTITY_MOVE pursuit runs about 190 ticks with no brain, tactical or reflex re-decision; the wake rule fires only for an orthogonal hostile; the give-up counters reset in a four-body cycle and never trip (causation inferred). This PR only shifts timing so these pairs enter the cycle (inferred). Follow-up: TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN.
- Kernel characterization pin re-recorded (q29, ruled in 7705100833): only lifecycle_full_coverage_world s42 moves (all 200 rows); dungeon_crawl and the unit corpus are unchanged; hash seeds 0 and 12345 identical; the main dump reproduces main's pin with 0 differences. Moves, main -> head:
  - default flags (3 ticks, first t151): body_died 2->1, gold_transaction 4->2.
  - rollback flags off (all_off_normal, 21211 -> 25232 events, differs from t0): contract_milestone_completed 1981->5544, cooperation_event 1102->1346, biological_state_changed 4936->5256, movement 3265->3102, stamina_changed 4582->4467, contract_offer_created 26->90, contract_offer_accepted 17->61, contract_completed 13->26, reputation_delta 26->52, group_joined 14->26, resource_harvested 2->9, world_emergence_event 10->15, xp_granted 7->4, combat_damage 12->16, combat_kill 2->1, wound_sustained 4->0, body_died 2->1.
  - The contract rise (milestone_completed 1981->5544, offers 26->90) is OBSERVED, UNTRACED.
- Cleanup after merge (S13/S11): the delete log is /mnt/data2/rpg-measure/engage-rejected/delete_log.txt.

## Test Summary
- q30 (head ec0e9bdd3, main 8701f6b36, final kit check_v10): 5868 passed, 4 failed, 2 xfailed, 1 xpassed (the non-strict hunting mark), 2 deselected (one extra_slow; the duckdb mining case, run alone: passes on head and main). Reds: the known slow defeat case (also red on main); test_duckdb_anomaly_summary_query (duckdb out of memory under the 3G cap), test_worker_lifecycle_in_process and test_pattern_mining_engine pass alone on head and main (memory pressure, inferred). ruff 228 rows on head, 231 on main, none new; health OK (2 new, 2 worse, report-only duplicates in files this PR does not touch); import contracts 17 kept, 0 broken; mypy executed, the baseline filter printed nothing, cache 28M written. Log: /mnt/data2/rpg-measure/lib/host_runs/q30/console.log.
- q31 SimQ anchor sample (head ec0e9bdd3 vs base 8701f6b36): cell for cell identical to q15: 36 PASS, 19 OUT, 16 new, 41 moved; the same 3 grade drops. Contract counts in the scored rows fall on 3 of 5 keys (observed, untraced; figures in the PR body). Log: /mnt/data2/rpg-measure/lib/host_runs/q31/console.log.
- check_v4 (head ac92bb75f, affected directories): 4537 passed, 3 failed: the known slow defeat case (also on main), the hunting case and the predator fixture, both changed since. mypy green; code health OK (2 new, 2 worse, none from this change).
- check_v5 (head 4b0fd2105): 9 passed + 1 xpassed (the non-strict hunting mark); main 4 passed + 1 xfailed; ruff 39 rows on head vs 41 on main, the one head-only row (a fixture docstring) fixed after the run.
- Two unit cases added for the review gaps (rpg-planner): a recent hit between two townsfolk gives no posture (wild-only condition), and the nearer of two targets wins (nearest first).
- check_v6 (head 556f5ff93): ruff clean; 7 passed; mutant `any_recent_hit` fails only the two-townsfolk case, mutant `no_order` only the nearer-of-two case.
- SimQ anchor sample (q15, head 7444a3e72 vs base 739952240, 5 keys x 8 offsets): head cells 36 PASS, 19 OUT, 0 PARTIAL; 16 new against base, 41 moved. 3 pillar grade drops: urban_political s42 200t ECONOMY B->C; frontier_living_world s42 200t INFORMATION S->A and NARRATIVE S->A. rpg-planner ruled the 16 known changes (the sample is a readiness check, not a CI gate); the drops' traced cause is named in the PR body. Log: /mnt/data2/rpg-measure/lib/host_runs/q15/console.log.
- q32 (head 351d1e841, after the review follow-up): test_engagement_candidates.py 10 passed, ruff clean. Log: /mnt/data2/rpg-measure/lib/host_runs/q32/console.log.

## Files Changed
- src/domains/combat_engagement/phase.py
- src/engine/engagement_candidates.py (new)
- src/engine/pipeline.py
- tests passing the selector to `apply()` (mechanical, no assertion change)
- src/engine/access_audit/declarations.py
- tests/fixtures/event_extractor_characterization/kernel_runs.jsonl (re-recorded)
- agent-working/tickets/todos/TCK-20261116-A-HUNGRY-HUNTER-... (progress line)
- agent-working/staging_artifacts/TCK-20261214-TOWN-AND-BEAST-PACK-... (investigation, plan, test_plan)
- tests/mechanic_scenarios/test_hunting_kill_to_meat.py
- tests/integration/domains/combat_engagement/test_phase4_combat_engagement_phase.py
- tests/unit/domains/combat_engagement/test_engagement_candidates.py
- docs/mechanics/02_combat_laws.md, docs/guidelines/intentional_divergences.md (2.269), docs/parity_ledger/combat_movement.yaml (COMB-367), docs/simulation/domains/combat_engagement_contract.md

## Completion Summary
Fixed: `CombatEngagementPhase` now chooses its target with the same test tactical targeting uses (`engine/hostility.relation`; legality is wider, divergence 2.269), so "engage" verdicts are no longer aimed at bodies nobody may attack, and such a body no longer hides a real enemy. The rejected rows were refused opportunity attacks; that a wild creature and the town do not fight is intended (decision 47). The re-anchor of the moved SimQ cells is TCK-20261214-ONE-RE-ANCHOR's, measured on main after this merges. Perf of the phase (69.1 -> 169.7 ms, 100 entities, one sample each) is a flag only. Owner #1093 7705100833 ("Merge #1133, then P1"): the urban diagonal no-hit jitter is pre-existing pursuit code on main (q24, q27, q28) and is fixed in TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN, not here. Contract completions fall on 3 of 5 sampled SimQ keys (observed, untraced; rpg-planner: no trace before readiness, the P1's sample compares the counts). Review (rpg-planner, #1133 comment 7709138300): test gaps left as follow-ups, not blocking: the recent-hit window expiring; a stale posture cleared while another attack target is seen; an equal-distance tie (the order comes from the spatial index, as with the old min()); the night integration test asserts no posture but not why.
