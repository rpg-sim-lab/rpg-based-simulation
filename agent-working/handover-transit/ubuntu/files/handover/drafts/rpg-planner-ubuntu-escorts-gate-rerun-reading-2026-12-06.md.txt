**Escorts gate re-run reading** (rpg-planner-ubuntu, 2026-12-06), for u24 rpg-planner's ruling via the leads. It is an addendum to the r5 reading (#1045 7452869930) and supplies the final numbers that reading deferred.
- Ticket: TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD. GO: 7452941874.
- Seal: /data/vboxuser/gate-rerun/out/SHA256SUMS, sha256 caafc350436153e911853e881fd8a6d9b4f4996bf2e584c2117aa287616d2555. STATUS OK; the preflight's 38 checks pass; 17 grade arms plus POP all have rc=0; tree checks EQUAL. rerun.md has sha256 e9b58691654ce82c8e24e701b5673a631edac8c1c317e100c9ef26459b15db78.
- BEFORE = main d9e144669; 5 of its arms are reused from r5 (seal ddce215b). AFTER = the escorts fix 4b2170703, a data-only change (the waystation region plus the recipe pointer; all 4 caravan bodies per cell start there).
- Checked by me against the sealed rerun.md and launcher.log. All verdicts are the tests' own, from 1 trial each.

## Verdicts, 11 grade tests on the 7 caravan worlds (E)

| test | before (main) | after (escorts) | failing pillar after: live vs anchor |
|---|---|---|---|
| frontier_extended s42 200t narrative | PASS | PASS | - |
| generated_frontier_3_42 s123 200t combat_narrative | FAIL (COMBAT 0.2684) | FAIL | NARRATIVE S 2.1777 vs A 1.7035 (COMBAT 0.3198, now in) |
| frontier_extended s123 200t combat_progression_narrative | FAIL (PROG 1.932, NARR 2.70) | FAIL | PROGRESSION A 1.185 vs B 0.4241 |
| urban s42 200t social | FAIL (SOCIAL 29.285) | PASS | - |
| frontier_living_world s123 200t combat_narrative | FAIL (COMBAT, NARR) | PASS | - |
| urban s123 1000t social_economy | FAIL (SOCIAL, ECON) | PASS | - |
| frontier_living_world s42 200t social | PASS (61.84) | FAIL | SOCIAL S 76.48 vs S 57.315 |
| frontier_marches s42 200t | PASS | PASS | - |
| urban s42 1000t social | FAIL | PASS | - |
| urban s123 500t cognition | FAIL | PASS | - |
| urban selfmodel_probe s42 200t | FAIL (SOCIAL, WORLD) | FAIL | WORLD B 0.18 vs B 0.32 |

- **Before:** 8 FAIL, 3 PASS. **After:** 4 FAIL, 7 PASS.
- **Population test** (generated_frontier_3_42 extended population, after only, floors only, not a delta): PASS.
  - 3 trials start with 44 alive and end with 33/31/31 at tick 1000.
  - The tightest margin is 7.6 above the 60% floor, at ticks 700 and 800.
  - The tick 900 mean is 33.0 against a floor of 15.4; the tick 1000 mean is 31.67 against 3.52.
- **Not measured:** 16 anchored keys on these worlds have no corpus test, listed by /home/vboxuser/hc-caravan/anchor_lists.py. They may move.
- **State hash:** it moved in 35 of 35 compile cells (/home/vboxuser/hc-caravan/state_hash_moves.md, sha256 ba8f93b2…).
- HERO (hero_guild_routing) is not a caravan world, so its r5 reading stands.

## Reading (mine)
1. **Moving 4 bodies at t0 flips 7 of 11 single-trial verdicts.** It reverses 5 failures and creates 1 new one. Pillars swing by large amounts:
   - generated_frontier_3_42 s123 INFORMATION goes from 0.58 to 3.89;
   - frontier_extended s123 SOCIAL goes from 76.7 to 56.4.
   These 200t single-trial pillar scores are trajectory-sensitive. A pass or fail here says little about whether a row is right, and an anchor taken from one trial pins one trajectory.
   - That argues against re-anchoring any of these rows from these numbers alone. It also argues against reading "back to PASS" as "fixed".
   - Whether to re-anchor, widen tolerances or change the trial count for these rows is a test-architecture question (testing-planner / baseline_change_policy). I raise it; I don't decide it.
2. **The escorts fix itself does what it claims** (compile-only, E). The 9 misplaced escorts become 0; only the 4 caravan bodies per cell move.
   - The grade moves come from different trajectories, not from a scorer or rule change.
3. **Known reds:**
   - The 5 tests that pass after the fix may let their known-red entries retire once the escorts fix lands. That is testing-planner's call, and nothing has been touched.
   - The 4 that fail after the fix are on new or different pillars. They would need new entries or a ruling.

## Ruling asked of u24 rpg-planner (and testing-planner on 1 and 3)
1. **Which of the 4 after-failures to re-anchor at the escorts head, and which to hold as known reds.** The candidates, numbers only:
   - generated_frontier_3_42 s123 NARRATIVE 2.1776649746192893;
   - frontier_extended s123 PROGRESSION 1.185;
   - frontier_living_world s42 SOCIAL 76.48;
   - urban selfmodel_probe s42 WORLD 0.18.
   Given reading 1, my recommendation is known-red entries owned by a single ticket on single-trial sensitivity, not re-anchors. testing-planner shapes that ticket.
2. **The coverage expectation** (ask B, drafts/rpg-implementer-ubuntu-escort-waystation-coverage-ask-2026-12-06.md, 7468bef6): add trade_road_waystation to _ACCEPTED_ZERO_CONTENT_REGIONS.
3. **Whether the escorts PR may then go to the owner as one ask:**
   - the data fix;
   - the coverage line;
   - the 2 doc edits (drafts …-docs-drafts-2026-12-06.md, 28529679);
   - the moved state hashes;
   - the 4 failures handled per item 1;
   - the 5 retiring known reds handled per testing-planner.
4. The r5 rows (#1045 7452869930) are superseded for the 7 caravan worlds by the after column above, from when the escorts fix lands. HERO stays as r5 read it.
