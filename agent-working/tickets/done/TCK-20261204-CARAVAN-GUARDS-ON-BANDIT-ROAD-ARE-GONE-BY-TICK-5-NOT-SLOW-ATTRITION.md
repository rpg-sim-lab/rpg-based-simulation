---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION
phase: done
date: 2026-12-04
tags: []
---

# TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION

## Title
The caravan guards on bandit_road are gone by tick 5, which isn't the slow attrition their ratified hazard exposure assumes

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner from lane B's urban fight-count Step A (TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3; S9 #1045 7405761675; output /mnt/data2/rpg-measure/urbanfights/i1_timeline.out, sha256 d4ce14123baf815e8d88c9a5d10d391d6568ceecdca02c622afa25e5c6b5d14f, executed).

In step 3's I1 round (/mnt/data2/rpg-measure/levelpace/i1/out, tabulation 3b6d4e5b), the two caravan guards spawned on bandit_road (ids 20 and 21 in the classic compile's id order, inspected) are gone at tick 5 in 14 of 15 cells across urban_political, crowded_frontier and frontier_living_world. The caravan merchants there (ids 18 and 19) are gone by about t35-170.

Divergence 2.30 (TCK-20260710-TOWN-COUNCIL-HAZARD-DA) ratified town_council's guards taking unmitigated NATURAL_TERRAIN drain on bandit_road as intentional, described as "slow attrition on a contested road over a long campaign". A loss at tick 5 is not slow attrition. Either the cause isn't the hazard (combat with the bandit scouts spawned beside them, or something else), or the hazard drain is far stronger than the ruling assumed.

## Scope
- Find the cause of the t5 losses, read-only first: the death_reason / outcome per id and seed, the hazard drain per tick against HP, and whether the bandit scouts strike them. Each run gets its own S9.
- Say whether 2.30's premise holds at today's values. If not, report the options to rpg-designer and the owner (content placement, immunity, hazard strength) before any change.

## Out of Scope
Any content or code change before the cause is shown and the designer and owner have ruled. Urban fight count (its own ticket).

## Acceptance Criteria
1. The cause of the t5 losses is shown with executed evidence, per world.
2. 2.30's "slow attrition" premise is stated as holding or not, with numbers.
3. Options are written, each labelled as a content or code change.

## Related Tickets
TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3 (where it was found); TCK-20260710-TOWN-COUNCIL-HAZARD-DA (divergence 2.30); TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND (the hazard can overwrite a same-tick combat outcome, which may hide the real cause).

## Related Docs
docs/guidelines/intentional_divergences.md 2.30; docs/mechanics/05_world_evolution.md §3; docs/parity_ledger/world_dynamics.yaml WORLD-029, WORLD-060.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20260710-TOWN-COUNCIL-HAZARD-DA/

## Related Code Areas
src/engine/environment (EnvironmentService.calculate_hazard_drain); data/content/social/factions.yaml; data/worlds/*/resolved/world.resolved.yaml (bandit_road placements)

## Assumptions / Open Questions
"Gone" in the i1 JSON is the levelling kit's gone_tick, i.e. the body left the live state. It is not yet split by death reason. The ids come from the classic compile's resolved order (inspected); seed doesn't change them.

## Durable state, lifecycle and clocks
None for the investigation.

## Problem
The caravan guards are lost at tick 5 in almost every gate cell, against a ruling that assumed slow attrition.
- Measured (Steps A and A2, investigation.md): 27 of 30 escorts in the 15 gate cells died of the regional hazard alone.
- bandit_road's hazard_level 2.0 drains int(2.0 x 10) = 20 HP per tick, every tick, against 120 HP, so the escort is lost at t5. A spawn tile that resolves to goblin_camp (3.0, 30 per tick) loses it at t3.
- Divergence 2.30's "slow attrition over a long campaign" premise never held.

## Approach
The investigation was first; the owner approved the fix (#1045 7410095274 item 1, "(a) Approve").
- **F1-a, data:** bandit_road's `hazard_level` goes 2.0 to 0.0 in the module `bandit_road_trade_pressure.yaml`. `hazard_kind: NATURAL_TERRAIN` is kept.
  - All 7 composing worlds change. The owner approved all 7 (#1045 7410894649), and the 7 resolved worlds were regenerated with `make world-resolve`.
  - Lead ruling #1045 7412824289: the regenerated files must pass as they are, and any test that reads report order is a STOP.
- **F2 (escort tiles that resolve to goblin_camp or old_mine) is not in this ticket.** It is disclosed in 2.30 and known limit 1.7, and fixed by `TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`.
- **F3, docs:**
  - 2.30 gets a measured Correction;
  - known limit 1.7 covers the 5 escorts still lost on overlap tiles;
  - known limit 1.8 covers the 4 corpus scores the fix moves.
- **Tests the fix moved** (owner #1045 7417469589):
  - the defeat-corpus test is re-sized to frontier_marches seed 45;
  - the corpse no-panic test drops the escorts 20 and 21, which now survive the road.
- **The corpse no-panic test then still panicked** from live bodies near the raider.
  - Adding bandits 14 and 17 to REMOVED (owner #1045 7436274415) did not fix it and was reverted. A re-site read found no passing site (owner #1045 7437053199).
  - The owner chose to isolate the fixture (#1045 7439011294): every body except raider 27 and the 3 pins is removed before every tick, as a rule (`KEPT = {27, *PINNED}`). The assertions are unchanged.
  - Before the edit, kit v6's isolate read passed on main 19043cc2b and on the branch: log `/mnt/data2/rpg-measure/caravanguards/chain_corpse_isolate_read.log` sha256 25890a1a, S9 #1045 7439384107. Owner final yes: #1045 7440330873.
- **Follow-ups filed:**
  - the corpus re-measure, `TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED`;
  - the drain scale and cadence, `TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN`;
  - the dead-terrain warning order, `TCK-20261204-CONTENT-VALIDATOR-DEAD-TERRAIN-WARNINGS-COME-OUT-IN-HASH-SEED-ORDER`.

## Revert Path
- Revert the PR's squash commit.
- That puts back `hazard_level: 2.0`, the 7 resolved worlds, the two test files, 2.30's text and known limits 1.7 and 1.8.
- No durable state or schema changes, so nothing needs migrating.
- **Works/doesn't signal:** the escorts are alive at t60 on bandit_road tiles (chain_guard_trace_v2's measure). After the fix, only the 5 overlap-tile escorts of known limit 1.7 are still lost.

## Implementation Notes
- **Investigation evidence (executed):**
  - Step A: chain_guard_trace.log sha256 198739c7, S9 #1045 7407926419.
  - Step A2: chain_guard_trace_v2.log sha256 7dc98309, S9 #1045 7409960708.
  - Strip occupants: chain_strip_occupants.log sha256 94bc73bb.
  - The moved tests: chain_road_moves_read.log sha256 bd8c96e4, S9 #1045 7416705302.
  - Defeat seeds: S9 #1045 7416844541.
  - The corpse panic reads (v3/v4): the panic came from the LOW_HP_RETREAT site (src/engine/tactical.py about 535-555, hp < 15%). It fled live bandits 14 and 17, not corpses.
  - Re-site: chain_corpse_resite_read.log sha256 1c137679, S9 #1045 7437707380. WINNER none. That log is garbled by a `tee /dev/stderr` truncation, so the record is site_out/*_cmp.out.
  - Isolate: chain_corpse_isolate_read.log sha256 25890a1a, VERDICT PASS.
- Kits are on evidence/caravan-guards-kit (v6 21e807776, caravan_road_moves_read.py sha256 231b06fe), not in this PR.
- **Not done here:** the plan's F5 hero_guild per-tick trace was not run (no chain for it in the evidence dir). Gate re-measures (F6) belong to the gate's own measurement.
- The divergence and known-limits docs changed. The Mechanics Bible and parity ledger did not, because neither states bandit_road's level:
  - WORLD-029 and WORLD-060 state the drain formula, which is unchanged;
  - ch05 §2 lists the module as one with a hazard_kind, which still holds.

## Test Summary
- **Chain v5** (full value-change scope on 6add61362): sha256 2e12acd9, log `/mnt/data2/rpg-measure/caravanguards/chain_caravan_road_tests_v5.log` sha256 e9c4fc97.
  - mypy 0 new errors.
  - code-health OK, with row diff branch 5 = main 5 (all report-only).
  - mechanic_scenarios: 239 passed.
  - tools: 6599 passed.
  - integration: 1148 passed, including the isolated corpse tests.
  - architecture: 262 passed.
  - unit: 1 failed, 12247 passed. The one red is `tests/unit/observability/test_live_anomaly_worker.py::test_worker_lifecycle_in_process`, DEGRADED != RUNNING: the worker's memory is 660.9 MB against a 512 MB limit after the long same-process run. It is the known long-run red `TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN`. Run alone on 6add61362 it passes ("1 passed", chain_road_tests_v5/anomaly_worker_alone.out).
- **Chain v4** (on a2be219a2; src and data byte-identical to 6add61362, only the corpse test differs): sha256 a0a7dd58, log sha256 1b5514c4.
  - slow_worlds (the 19 slow files that build the 7 worlds): 11 failed, 65 passed. The 11 are `tests/unit/worldassembly/test_corpus_diversity.py` grade-stability ids, the same 11 as chain v3. The scores the road fix moves are known limit 1.8, re-anchored by the re-measure ticket.
  - extra_slow_worlds: 1 failed (`tests/regression/test_behavioral_5k.py`, a known red; owner #1045 7436251301 item 2 re-dated its entry to after the systemic_foundation milestone, rebaseline ticket `TCK-20261007-BEHAVIORAL-5K-REBASELINE-AFTER-THE-STARVATION-CHAIN-LANDS`), 11 passed.
  - Its integration red was the corpse test before isolation. It is green in chain v5.

## Files Changed
- data/content/world_modules/bandit_road_trade_pressure.yaml (hazard_level 0.0)
- data/worlds/{crowded_frontier,frontier_extended,frontier_living_world,frontier_marches,generated_frontier_3_42,simq_scale_stress_seed42,urban_political}/resolved/{world.resolved.yaml,assembly_report.json,provenance_manifest.json,validation_report.json}
- tests/mechanic_scenarios/test_entity_death_authority_boundary.py (CORPUS_SEED 45)
- tests/integration/observability/test_a_dead_body_is_not_a_perceived_threat_through_the_real_kernel.py (isolated fixture)
- docs/guidelines/intentional_divergences.md (2.30 Correction), docs/engine/known_limitations.md (1.7, 1.8), docs/REGISTRY.yaml
- agent-working/tickets/todos/ (the 4 follow-up tickets), and this ticket and its artifacts

## Completion Summary
- AC1: the cause is shown per world with executed evidence: hazard alone, 27 of 30.
- AC2: 2.30's premise does not hold: 20 HP per tick against 120, lost at t5.
- AC3: the options C1-C5 are written, each labelled.
- The approved fix (F1-a) landed. bandit_road carries no hazard in all 7 worlds, and the escorts on road tiles survive.
- Stated limits:
  - 5 of 30 escorts on overlap tiles (known limit 1.7, follow-up ticket);
  - 4 moved corpus scores (known limit 1.8, known reds until 2026-12-31);
  - the corpse test now runs an isolated fixture.
- Owner ids: 7410095274, 7410894649 and 7412824289 (lead ruling), 7417469589, 7436274415 (reverted), 7437053199, 7439011294, 7440330873.
