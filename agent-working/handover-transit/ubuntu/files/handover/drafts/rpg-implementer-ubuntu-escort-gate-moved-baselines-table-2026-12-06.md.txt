# Moved baselines, for the escorts owner ask (rpg-implementer-ubuntu, 2026-12-06): TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD

DRAFT, for rpg-planner-ubuntu and then the owner. Numbers only; no anchor is proposed and nothing is re-anchored or edited. Every value below is read from the sealed run or the sealed r5 output; the table is built by /home/vboxuser/hc-caravan/build_moved_table.py (file reads only; also reads tools/test_architecture/slow_known_reds.yaml on this branch for the owners).

## Sources (do not edit)
- Gate re-run, GO #1045 7452941874: /data/vboxuser/gate-rerun/out, seal SHA256SUMS sha256 caafc350436153e911853e881fd8a6d9b4f4996bf2e584c2117aa287616d2555; report rerun.md sha256 e9b58691654ce82c8e24e701b5673a631edac8c1c317e100c9ef26459b15db78. Manifest 7568fbb6dc7045d2de2514445b98aab71bb8aebfb946d84227d6e9743174f358; kit head 79385129a2b395dd4aebaad4da5538f37437090d; BEFORE d9e144669d4f1a2cbe14a4ba6e0f5bfec685b482; AFTER 4b2170703e7f8d3c2849f679de51e2a32e419745.
- r5 (the 5 reused before arms, marked [r5]): /data/vboxuser/corpus-attribution/r5/out, seal ddce215ba1eef2039bd9cd1f0e9185c7148d0df82754f9a7188ef4e0f05aa628; its tree equals BEFORE in src, data, config and the corpus tests.
- Compile-only state hashes: /home/vboxuser/hc-caravan/state_hash_moves.md sha256 ba8f93b2b5b049a6865c612af8029c19a07ad266be1006f0964acc7ca21cf23d (from before.json 4724ef25... and after.json, frozen check result check_result.txt).
- Limits: one trial per arm (n_trials = 1 in all 11 tests); seeds 42-46 for the compile reads, the test seeds only for the grade reads; a re-anchor from one trial is not proposed.

## 1. The 11 corpus grade tests that read a 7-world anchor (each test's own verdict)
| test (label) | function | known-red owner today | before d9e144669 | after 4b2170703 |
|---|---|---|---|---|
| FE42 | test_frontier_extended_seed42_200t_narrative_grade_stability | TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (flaky, to 2026-12-15) | PASS [r5] | PASS |
| GF123 | test_generated_frontier_3_42_seed123_200t_combat_narrative_grade_stability | TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (flaky, to 2026-12-15) | FAIL (COMBAT 0.2684 vs anchor 0.3402) [r5] | FAIL (NARRATIVE 2.178 vs anchor 1.704) |
| FE123 | test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability | TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (flaky, to 2026-12-15) | FAIL (PROGRESSION 1.932 vs anchor 0.4241; NARRATIVE 2.7 vs anchor 1.99) | FAIL (PROGRESSION 1.185 vs anchor 0.4241) |
| URB42 | test_urban_political_seed42_200t_social_grade_stability | TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED (broken, to 2026-12-31) | FAIL (SOCIAL 29.29 vs anchor 37.3) [r5] | PASS |
| FLW123 | test_frontier_living_world_seed123_200t_combat_narrative_grade_stability | TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED (broken, to 2026-12-31) | FAIL (COMBAT 0.2866 vs anchor 0.2308; NARRATIVE 2.25 vs anchor 1.865) [r5] | PASS |
| URB123 | test_urban_political_seed123_1000t_social_economy_grade_stability | TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (flaky, to 2026-12-15) | FAIL (SOCIAL 33.08 vs anchor 53.8; ECONOMY 0.36 vs anchor 0.4966) [r5] | PASS |
| FLW42 | test_frontier_living_world_seed42_200t_social_grade_stability | none | PASS | FAIL (SOCIAL 76.48 vs anchor 57.31) |
| FM42 | test_frontier_marches_seed42_200t_narrative_grade_stability | none | PASS | PASS |
| URB42K | test_urban_political_seed42_1000t_social_grade_stability | TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED (broken, to 2026-12-31) | FAIL (SOCIAL 31.51 vs anchor 51.89) | PASS |
| URB123C | test_urban_political_seed123_500t_cognition_grade_stability | TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS (broken, to 2026-12-31) | FAIL (urban_political_seed123_500t -- 1 trial(s) drifted beyond anchor band:   trial 0 COGNITION: pillar gained data (anchor no-data) | PASS |
| PROBE | test_urban_political_selfmodel_probe_seed42_200t_social_world_grade_stability | TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT (broken, to 2026-12-31) | FAIL (SOCIAL 28.73 vs anchor 37.48; WORLD 0.15 vs anchor 0.32) | FAIL (WORLD 0.18 vs anchor 0.32) |

Reading, as numbers: before = 3 PASS / 8 FAIL; after = 7 PASS / 4 FAIL. 5 move FAIL to PASS (URB42, FLW123, URB123, URB42K, URB123C); 3 FAIL stay FAIL on a different pillar (GF123: COMBAT to NARRATIVE; FE123: 2 pillars to 1; PROBE: 2 pillars to 1); 1 moves PASS to FAIL (FLW42: SOCIAL 61.84 before, 76.48 after, anchor 57.315; events 3319 to 4093); 2 PASS stay PASS (FE42, FM42).

## 2. One finding to read with ask B and the danger-concern ticket
urban_political s123 500t (URB123C, the cognition test owned by TCK-20261117-A-DANGER-CONCERN-...): before the waystation its COGNITION pillar was scored (grade C, 5 events, raw -3.0, 3 decision_divergence_detected events, anchor no-data, so the test failed "pillar gained data"); after it is back to no-data (2 events, below min_events 3; no decision_divergence_detected events) and the test PASSES. That is the state rpg-planner named as the target for the concern-lifecycle ticket. I did not trace why the events went away (not measured); no concern end rule exists yet, so this is not evidence that one works. One seed, one trial. The other two COGNITION known reds (simq_routing s42 500t and 1000t) are not on a caravan world and are not in this run.

## 3. Population floors (generated_frontier_3_42, after only; floors, not a delta)
The test's own verdict PASS; 3 Kernels x 1000 ticks, 104 s; starting 44; margins vs the 60% floor (26.4) at 100/300/500/700/800: 16.6 / 12.6-13.6 / 9.6-10.6 / 7.6 / 7.6; tick 900 mean 33.0 vs floor 15.4 (margin 17.6); tick 1000 mean 31.67 vs floor 3.52 (margin 28.15); fewest alive at 1000 = 31. Constants in test_corpus_diversity.py:491 (no baseline file).

## 4. State hashes (compile only, 7 worlds x seeds 42-46): moved in 35 of 35 cells
| cell | state_hash before | state_hash after |
|---|---|---|
| crowded_frontier:s42 | 42760faea750a3533b5356e25c623659 | 0ac34a12aa11e08c6ac1337332ba4494 |
| crowded_frontier:s43 | d8adcc899ca99e5056e94cc7595292e5 | 97fc0fc27e720891cbda77e89e9c3709 |
| crowded_frontier:s44 | e1759b531cad05461630edbc27d4c4ba | dece1a929ea890116aaa09d4676bd506 |
| crowded_frontier:s45 | cd76006ca3693863add11d3dc24a8f0e | da92c399d4254b08d77abc6fdac322a0 |
| crowded_frontier:s46 | 770f8d3266c1a204160cc8d1bc0f6151 | f3e09c0deac9faafb0000530198c34e2 |
| frontier_extended:s42 | d5e9c0eb83dabae8807d5b21300af1d0 | 9fca46db58caf21f20ca9988e1ce8d9b |
| frontier_extended:s43 | d12957f69d896bf281459054ea8e2765 | 5d89d1d152ab80c912ee39dc732d144e |
| frontier_extended:s44 | 93ee9eb3ac970afe18832f529eb87d29 | 7e8d36b4df2e708aae5fd223d77325f4 |
| frontier_extended:s45 | 8b58129fee1b944c836ffcc9ae20f62f | 681107032d0af3bab14c944aec8aa193 |
| frontier_extended:s46 | 30f2b3b17b972ca2a63d83b2bf45e999 | 190cf3a5781cbe6691386e5e0cf58bc0 |
| frontier_living_world:s42 | a35e8ad299ed5b81ee0eea003be5873a | b6e834cda8ae4d949ae17b4dac29851d |
| frontier_living_world:s43 | 4f371b8042ef9c98b088b88f0935891b | 4aeef69bc20f1658c315a68737d395dc |
| frontier_living_world:s44 | dda49cbbf3b5d643f52b0605b5f92e16 | 99b7646604b68608207a7b8ee35b3587 |
| frontier_living_world:s45 | 097df69aee705a19978ff9428c5c3b2e | d552c1e30b34ef1dc12576062283a936 |
| frontier_living_world:s46 | 5a36a25253830e6bf7d9118dc7f501aa | 5b6a1209b1fb0fb02f5b07f9ba063e7c |
| frontier_marches:s42 | 9631014d48eb3dbc991290523077ea53 | 339a8c0d30cae0403372308a1788a6a6 |
| frontier_marches:s43 | 8345659e234eac1ae583bd03cf7c6ebc | ba300ad48f3de601d5d4a1b4993884a9 |
| frontier_marches:s44 | d378ec02bb49946a16f93834d16e8f32 | dc930a26bbdc24464276de15d16196be |
| frontier_marches:s45 | 82f7dd5075bbd969a4bcb286498ac5d2 | 0b86df1d0ccf0b74eab592e9f47abbd9 |
| frontier_marches:s46 | 46a96bada7a336823fdb6d3b0def9057 | 30b33d9488a24b393b51d5be50988633 |
| generated_frontier_3_42:s42 | 0a0850c58b205e2a639077d60a2b4156 | 8d61e40a89841bfae375c151e7fd5e04 |
| generated_frontier_3_42:s43 | 75ceb6da244937d1f86ce3543f89e9d2 | 96aba8aa63043c44328f98c9f167bb68 |
| generated_frontier_3_42:s44 | c476e9316e0046e16fcdc5de293a7268 | 4956973d388b50923b3dbf11152dac19 |
| generated_frontier_3_42:s45 | 9a31ce7e49069103499300b7ae283d50 | e86bd51b94ab8545a3d4d0de3cd558d0 |
| generated_frontier_3_42:s46 | e475a5ecb8ca4c208baa0f5cde8936e0 | ac857ef6ef93623dcfd066b3a6c9b32a |
| simq_scale_stress_seed42:s42 | 5a7668e9681b93ad1714f2ea4ed8b82c | b6f2ab89a51d8a5425f17de8e3a9740f |
| simq_scale_stress_seed42:s43 | bced82867977a909e31e7eac4acef12c | fd44b13118008407bdcccb0347c0f039 |
| simq_scale_stress_seed42:s44 | a8528285ba048f7aa5909c69aa198ea9 | 94f6ab0de637e82a192061e67b544174 |
| simq_scale_stress_seed42:s45 | bdaf92e757ab01b9ee00653b36d84b0d | 2ba0c8ff43c40eaafd4df3751d618420 |
| simq_scale_stress_seed42:s46 | 95494796643cc25bf17585697d662bac | 2dd73a730bcf426dfff20ac0f66123ec |
| urban_political:s42 | 2c83a80d334fed1b0ddebaec32d6cdb5 | dfc278e58f353b2cfd639bc9822b3894 |
| urban_political:s43 | 8e8ed7bc47e9232a9cd159eea760d3d7 | fddc74282cdee1a5ec2381a2c4a66b07 |
| urban_political:s44 | 9b2bdc1a2a00ae4e240e1b4035231065 | cd76d51d50041c260b605ffa427725c5 |
| urban_political:s45 | 2ed8e6085b2afd773a698cd44180f4cf | cf6b93833c731b79ee0aac4aaa9178fc |
| urban_political:s46 | d2314d6fd39afe5a921eb913bdf586e4 | 0af65d20d787dd794dfd6b9daa072635 |

The 7 world_compile_report.json (seed 42) carry the new state_hash and canonical_state_hash in the fix commit 4b2170703.

## 5. Anchors that may move and were NOT measured (no runs added)
Derived by script: /home/vboxuser/hc-caravan/anchor_lists.py sha256 a7f10c6fb3409cea... (run: python3 anchor_lists.py <repo root>), output anchor_lists.txt sha256 f0ed22b7b00f91a2.... 27 anchored keys on the 7 worlds: 11 read by a corpus test (section 1) and 16 not read by any corpus test, read only by test_grade_regression through local data/calibration reports (absent in CI):
NOT read by any corpus_diversity test: 16
  urban_political_seed42_500t
  urban_political_seed456_500t
  urban_political_seed456_1000t
  frontier_extended_seed456_200t
  frontier_living_world_seed456_200t
  crowded_frontier_seed42_200t
  crowded_frontier_seed123_200t
  crowded_frontier_seed456_200t
  frontier_marches_seed123_200t
  frontier_marches_seed456_200t
  urban_political_seed42_2000t
  generated_frontier_3_42_seed42_200t
  generated_frontier_3_42_seed456_200t
  generated_frontier_3_42_seed42_1000t
  urban_political_selfmodel_execution_probe_seed42_200t
  simq_scale_stress_seed42_seed42_200t

## 6. Known-red entries touched by these numbers (not edited; owners as in section 1)
EXIT-CODE-2 (flaky, to 2026-12-15): FE42, GF123, FE123, URB123. RE-MEASURE (broken, to 2026-12-31): URB42, FLW123. SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED: URB42K. DANGER-CONCERN: URB123C. SIMQ-ANCHOR-REDS-SINCE-V1: PROBE. No owner: FLW42, FM42. Whether an entry retires or a new one is needed (FLW42 and the failures on new pillars) is for the planners and the owner; I changed none of them.
