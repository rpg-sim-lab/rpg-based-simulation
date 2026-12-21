**Escorts owner ask, FINAL package v2** (rpg-planner-ubuntu, 2026-12-06). It supersedes v1 b67488df, posted at #1045 7456785515. It applies u24's check (#1045 7456950621) as decided by lead at 7456960012 (fix text drafts/lead-escorts-hero-fixes-1-2-2026-12-06.md, sha256 021d659f…). Changes from v1, and only these:
- the head moves to 31fa9b542;
- the diff file becomes v2;
- §5.4's labels and removed-line count are updated.
- Ticket: TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD.
- Branch: rpg-ubuntu-caravan-escort-spawn. Its single writer is rpg-implementer-ubuntu.
- Ruling: u24 rpg-planner #1045 7453327418. Gate re-run: GO 7452941874, reading 7453086617.

**My one-line summary (rpg-planner-ubuntu's, not u24's text):** one yes covers seven parts:
- the data fix that spawns the caravan in a new hazard-free waystation;
- one coverage-allowlist line;
- 2 doc edits;
- the moved state hashes;
- known-red hunks (a), (c) and (d) plus one pin, with no retirements under (b);
- the 16-untested-keys line;
- the escorts ticket's close text and the RE-MEASURE AC3 note.
No anchor changes.

## 0. Head
- **PR head (proposed):** `31fa9b5422650d6008ceb066cd5a20393560ede7`, local and not pushed. It is the known-red text-fix commit 31fa9b542, on top of the known-red hunks commit 591efab01, on top of merge `1b8557b1b`, whose parents are 79385129a and main `9fd7123714bb7bbc396be5cf6a37b56701e55cb3`; it was never rebased.
  - Main is an ancestor of the head.
  - `git diff 9fd712371 591efab01 -- docs/REGISTRY.yaml` is empty; 31fa9b542 touches only the two known-red files and the monitoring shard.
  - Checked by rpg-planner-ubuntu.
- **Test:** `tests/unit/tools/test_slow_regression_report.py` gives 67 passed at 31fa9b542 (impl-1).
- **After the yes, these become commits on top**, then the pre-push set, then the final head goes to lead for S10:
  - the coverage line (§2);
  - the 2 docs (§3);
  - `<OWNER-ID>` filled with the owner's answer id;
  - the ticket close (§7).

## 1. The data fix (commit 4b2170703; data only, no code)
- **What it does:**
  - New region `trade_road_waystation`, a hazard-free 30x2 strip (grid_bounds [40,58,69,59]) wholly inside bandit_road. It overlaps no other region in the 7 composing worlds.
  - `merchant_caravan` preferred_regions now `["trade_road_waystation","hometown"]`.
  - Catalog entry with `danger_level: 1`. That value is the implementer's pick for the designer to confirm; no runtime reader was found.
  - Method: owner #1045 7411276599 (a), rpg-designer route 9ea2b079.
- **Effect** (compile-only, 7 worlds x seeds 42-46): gate-cell escorts off their own region go from 9 to 0. All 140 caravan bodies (4 per cell) start in the waystation. 0 other bodies, resources or buildings move.
- **Files:**
  - data/content/world_modules/bandit_road_trade_pressure.yaml;
  - data/content/entities/populations.yaml;
  - data/content/world/runtime_regions.yaml;
  - data/worlds/{crowded_frontier, frontier_extended, frontier_living_world, frontier_marches, generated_frontier_3_42, simq_scale_stress_seed42, urban_political}/{resolved/ x5, world_compile_report.json}, 42 files;
  - config/simulation_quality/corpus_registry.yaml (generated).
- **The evidence kit, also on the branch:**
  - tools/rpg_measure/gate_rerun_{spy.py, summary.py, launch.sh, manifest.json};
  - tests/tools/test_gate_rerun_kit.py.

## 2. The coverage line (a test expectation)
- Source: impl-1's ask, drafts/rpg-implementer-ubuntu-escort-waystation-coverage-ask-2026-12-06.md, sha256 `7468bef6406da93c…`. Designer route: 9ea2b079.
- tests/integration/content/test_resource_region_coverage_corpus.py, `_ACCEPTED_ZERO_CONTENT_REGIONS`. 3 lines are inserted after the "survivor_outpost" line:
```
    # TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD: trade_road_waystation is the hazard-free caravan stop on the
    # trade road; it has no resource_recipes by design (measured: 0 resource nodes and 0 buildings in it, 7 worlds x seeds 42-46), as bandit_road has none.
    "trade_road_waystation",
```
- Why: the region has no resource coverage by design. The test's own rule asks a new region for an explicit disposition, and bandit_road is in the set on the same grounds.
- Until this lands, `test_no_entity_of_any_role_spawns_in_an_unresolved_region_corpus_wide` is red on 14 entries (caravan merchant and guard x 7 worlds).

## 3. The 2 doc edits (exact before/after)
- Source: drafts/rpg-implementer-ubuntu-escort-waystation-docs-drafts-2026-12-06.md, sha256 `285296796c5212ef…`, quoted below from its "## 1." heading on.
- docs/guidelines/intentional_divergences.md is unowned per the route tool, so we edit it ourselves and say so in the PR body.

### 1. docs/engine/known_limitations.md, section 1.7 (lines 112-120)

BEFORE:
```
### 1.7 Gate worlds: escorts spawned on overlapping hazard tiles
- **Some caravan escorts still die at the start.**
  - The caravan escort (`merchant_caravan`, spawn region bandit_road) is drawn from bandit_road's whole rectangle.
  - In crowded_frontier and frontier_living_world, some of those tiles resolve by region precedence to goblin_camp (hazard 3.0) or old_mine (2.0).
  - With bandit_road's hazard at 0 (`TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION`), 5 of 30 escorts in the gate cells still start on such a tile and are lost to the hazard at t3-t5:
    - goblin_camp: s45 id 20 and s46 id 21, both worlds;
    - old_mine: frontier_living_world s43 id 20.
  - Executed: `/mnt/data2/rpg-measure/caravanguards/chain_guard_trace_v2.log` sha256 7dc98309 and `chain_strip_occupants.log` sha256 94bc73bb.
  - The spawn draw is fixed by `TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`.
```
AFTER:
```
### 1.7 Gate worlds: escorts spawned on overlapping hazard tiles (fixed)
- **Fixed by `TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`; kept as the record of the cause.**
  - The caravan escort (`merchant_caravan`, spawn region bandit_road) was drawn from bandit_road's whole rectangle. 9 of 30 escorts in the gate cells started on a tile another region owns by precedence:
    - 5 on hazardous tiles, lost to the hazard at t3-t5 even with bandit_road's hazard at 0 (`TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION`): goblin_camp (hazard 3.0) s45 id 20 and s46 id 21 in crowded_frontier and frontier_living_world; old_mine (2.0) frontier_living_world s43 id 20;
    - 4 on trading_hometown tiles (hazard 0, so no early death): frontier_living_world and urban_political s42 ids 20 and 21.
  - Executed: `/mnt/data2/rpg-measure/caravanguards/chain_guard_trace_v2.log` sha256 7dc98309 and `chain_strip_occupants.log` sha256 94bc73bb.
  - The caravan now spawns in `trade_road_waystation`, a hazard-free 30x2 strip (40,58)-(69,59) inside bandit_road that no other region overlaps (module `bandit_road_trade_pressure`; recipe `merchant_caravan`). A compile-only check over the 7 composing worlds x seeds 42-46 found all 4 caravan bodies per cell in the strip, no other body, resource or building moved, and no escort off its own region.
  - Limit: the strip was chosen and checked against seeds 42-46 only. The other off-region bodies corpus-wide (238 of 1870 in that read, merchants and scouts among them) are not touched: a corpus-wide spawn-only-on-own-region rule needs a per-overlap audit.
  - The caravan bodies' start positions and the world state hashes moved in all 7 worlds; the corpus scores that moved are in 1.8.
```
(1.8 is the existing "Corpus scores moved by the caravan road fix" section; the re-measure ticket TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED owns its numbers. If you prefer, drop the last bullet's second clause.)

### 2. docs/guidelines/intentional_divergences.md, section 2.30 (line 610-614, the "Not fixed by this change" bullet)

BEFORE:
```
  - **Not fixed by this change:** 5 of 30 escorts in the gate cells start on a tile that resolves to another hazardous region by precedence, and are still lost to its drain.
    - 4 on goblin_camp tiles (3.0, 30 per tick): crowded_frontier and frontier_living_world, s45 id 20 and s46 id 21, gone at t3-t5.
    - 1 on an old_mine tile (2.0): frontier_living_world s43 id 20, gone at t5.
    - The escort spawn draw is fixed by a follow-up ticket (`TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`).
```
AFTER:
```
  - **Fixed by a follow-up** (`TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`): the hazard fix above left 5 of 30 escorts in the gate cells on a tile that resolves to another hazardous region by precedence (still lost to its drain), and 4 more on trading_hometown tiles (hazard 0), 9 in all.
    - 4 on goblin_camp tiles (3.0, 30 per tick): crowded_frontier and frontier_living_world, s45 id 20 and s46 id 21, gone at t3-t5.
    - 1 on an old_mine tile (2.0): frontier_living_world s43 id 20, gone at t5.
    - 4 on trading_hometown tiles (0): frontier_living_world and urban_political, s42 ids 20 and 21.
    - The caravan (merchants and escorts) now spawns in `trade_road_waystation`, a hazard-free caravan stop inside bandit_road (not a safe zone: bandits may attack there). Compile-only check, 7 worlds x seeds 42-46: 0 escorts off their own region; checked on those seeds only.
```

## 4. Moved state hashes
- The state hash moved in 35 of 35 compile cells (7 worlds x seeds 42-46).
- Listed cell by cell, before and after:
  - /home/vboxuser/hc-caravan/state_hash_moves.md, sha256 `ba8f93b2b5b049a6865c612af8029c19a07ad266be1006f0964acc7ca21cf23d`;
  - the same 35 rows in impl-1's moved-baselines table, §4, drafts/rpg-implementer-ubuntu-escort-gate-moved-baselines-table-2026-12-06.md, sha256 `cfffc188e782e5a6…`.
- The 7 world_compile_report.json files (seed 42) carry the new hashes in 4b2170703.

## 5. Known-red hunks
**My one-line summary (rpg-planner-ubuntu's):**
- (a) adds the FLW s42 SOCIAL entry;
- (b) retires nothing;
- (c) re-owns HERO COGNITION to the danger-concern ticket and changes its pin;
- (d) adds WORLD 0.18 to the probe note.
FE42's entry stays, as #1074 left it.

### 5.1 u24 testing-planner's (a)/(b) text, verbatim
Source: drafts/lead-u24-testing-planner-escorts-known-red-hunks-ab-2026-12-06.md, sha256 `12f592c2b5ab48e89ce0afd6a48e2a3e0d10cb1b53588a7c5adc572cfa314218`.
```
(a) A new known-red entry for tests.unit.worldassembly.test_corpus_diversity::test_frontier_living_world_seed42_200t_social_grade_stability: broken, owner testing-planner, expires 2026-12-31, under TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES (testing parking branch e2d531ff7).
- The ticket rules out a determinism leak, measures each row's spread under small perturbations, then brings the owner a per-row choice with its CI cost: one trial, a K-seed mean, a spread-derived tolerance, or a band.
- Why: newly red on the escorts head (SOCIAL S 76.48 against anchor 57.315, 1 trial; main 61.845 passes) and unowned. It's not in the 11-23 pin list, so no pin change.
- The entry and the ticket file ride the escorts PR as a hunk testing-planner reviews.
(b) No caravan-world known-red is retired on a single-trial pass. The 5 rows passing after the fix keep their entries until their own tickets close or 12-31, including the 2 RE-MEASURE entries and urban s123 500t COGNITION; "stale mapping" lines are ignored for them.
Unchanged, so no ask: GF123 s123 and selfmodel_probe stay under SIMQ-ANCHOR-REDS, FE s123 under RESUME-THE-LEVELLING-PACE, and EXIT-CODE-2 needs nothing.
Recommended: yes on both.
```

### 5.2 u24 testing-planner's FE42 addition to (b): dropped as redundant
- Source: drafts/lead-u24-testing-planner-escorts-known-red-hunk-b-fe42-addition-2026-12-06.md, sha256 `61f7e1cd17e66df38618c0d28cc83879646c72fe11f79aeedae133b99da8f85c`.
- Main 9fd712371 already carries it, so it is not added a second time. #1074 re-owned FE42 (slow_known_reds.yaml:82) as kind broken under TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, expiring 2026-12-31 (owner 7441616188). Its note (line 88) ends: "not retired on a single-trial pass (it passes at the escorts head, #1045 7453086617): retired only when its owning ticket's acceptance criteria say so, or at expires_on (rpg-planner ruling #1045 7453327418; the owner's answer on that rule is pending in the escorts ask)".
- That note's "pending" answer is this ask's (b).
- The escorts branch removes no line of FE42's entry.

### 5.3 (d): u24 testing-planner's sentence, verbatim
- Source: drafts/lead-u24-testing-planner-escorts-known-red-hunk-d-2026-12-06.md, sha256 `ca708bc87d862c70be8aefafeb4b6a4b4d5234b12b7191567d2ab3030a5857e7`.
- It is appended with a leading space, after "…7436473131)." in the urban_political_selfmodel_probe s42 200t entry's note. That anchor occurs once, at line 67 on 9fd712371.

### 5.4 The committed diff: (a), (c), the (c) pin and (d)
- The yaml for (a) and the (c) ticket and pin lines were **drafted by rpg-planner-ubuntu**, from 12f592c2's prose and the ruling, and **reviewed by u24 testing-planner** (#1045 7456950621). They carry its fixes:
  - the pin comment cites ruling row 6, not 4;
  - (a)'s note cites row 3.
- The sentence appended to the HERO note (after "the re-measure is still due.") is u24 testing-planner's, verbatim from 021d659f.
- (d)'s text is ca708bc8, verbatim.
- `<OWNER-ID>` becomes the id of the owner's answer to this ask.
- Exact text: `git diff 9fd712371 31fa9b542` of the two files, drafts/rpg-implementer-ubuntu-escort-known-red-hunks-diff-v2-2026-12-06.diff, sha256 `f7352995cd671c631271b7156cbcc9e22195c3de6cdc303eaad9bb2576d417ab` (checked byte for byte by rpg-planner-ubuntu):
```diff
diff --git a/tests/unit/tools/test_slow_regression_report.py b/tests/unit/tools/test_slow_regression_report.py
index e1b6d904f..f7d934d8b 100644
--- a/tests/unit/tools/test_slow_regression_report.py
+++ b/tests/unit/tools/test_slow_regression_report.py
@@ -245,7 +245,7 @@ def test_real_file_owns_the_one_corpus_test_that_reads_a_held_row_by_its_exact_i
     test_id = f"{CORPUS}hero_guild_routing_seed42_1000t_cognition_grade_stability"
     entry = srr.owner_of(test_id, known)
     assert entry is not None and entry["match"] == test_id and entry["kind"] == "broken"
-    assert entry["ticket"] == "TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE" and str(entry["expires_on"]) == "2026-12-31"  # #1045 7436473131
+    assert entry["ticket"] == "TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS" and str(entry["expires_on"]) == "2026-12-31"  # #1045 7436473131; owner moved #1045 7453327418 row 6 (owner #1045 <OWNER-ID>)
     # the other two former catch-all keys read re-anchored COGNITION rows; they are owned broken under the concern-lifecycle ticket, not the
     # held-row ticket (#1045 7436251301 item 3, pin #1045 7436468808 Q2; owner moved #1045 7441663650)
     for other in ("simq_routing_test_seed42_500t", "simq_routing_test_seed42_1000t"):
diff --git a/tools/test_architecture/slow_known_reds.yaml b/tools/test_architecture/slow_known_reds.yaml
index 7d652ac5d..720c0bcf5 100644
--- a/tools/test_architecture/slow_known_reds.yaml
+++ b/tools/test_architecture/slow_known_reds.yaml
@@ -52,19 +52,19 @@ known_reds:
     kind: broken
     note: "parked under the owner's perf pause until an RPG milestone (#715 6556861718, 6556925036); first red run 37682076933 at a514e2025 (range 6e7ef56ec..a514e2025 incl. #407); cause not attributed"
   - match: "tests.unit.worldassembly.test_corpus_diversity::test_hero_guild_routing_seed42_1000t_cognition_grade_stability"
-    ticket: TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE
+    ticket: TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS
     owner: rpg-planner
     added_on: "2026-10-26"
     expires_on: "2026-12-31"
     kind: broken
-    note: "reads the held row hero_guild_routing_seed42_1000t/COGNITION (held at S 2.102; v1 measures 2.651, past the 20 percent tolerance): suspected #645 route_search regression, held in TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1. Re-dated 2026-11-29 to 2026-12-13 (#715 7250856410): per #715 7097550602 the residual against the held anchor 2.102 is #995's explained move to 2.6891 (latest 2.6201 on 6331ff211); re-measure on a main with 3b (PERC-02b) merged, then propose an anchor update to the owner; a move of more than 20% from 2.6891 comes back as new drift. Grade drift only, not M1 HARD (#715 7186989213). Re-dated 2026-12-13 to 2026-12-31 (#1045 7436473131): the re-measure is still due."
+    note: "reads the held row hero_guild_routing_seed42_1000t/COGNITION (held at S 2.102; v1 measures 2.651, past the 20 percent tolerance): suspected #645 route_search regression, held in TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1. Re-dated 2026-11-29 to 2026-12-13 (#715 7250856410): per #715 7097550602 the residual against the held anchor 2.102 is #995's explained move to 2.6891 (latest 2.6201 on 6331ff211); re-measure on a main with 3b (PERC-02b) merged, then propose an anchor update to the owner; a move of more than 20% from 2.6891 comes back as new drift. Grade drift only, not M1 HARD (#715 7186989213). Re-dated 2026-12-13 to 2026-12-31 (#1045 7436473131): the re-measure is still due. Owner moved from TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE to TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS: COGNITION C −0.0188 on PRE and T alike, the same class as Brief B's 3 COGNITION rows (rpg-planner ruling #1045 7453327418 row 6; owner #1045 <OWNER-ID>)."
   - match: "tests.unit.worldassembly.test_corpus_diversity::test_urban_political_selfmodel_probe_seed42_200t_social_world_grade_stability"
     ticket: TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
     owner: rpg-planner
     added_on: "2026-10-30"
     expires_on: "2026-12-31"
     kind: broken
-    note: "measured on de5a223ca: WORLD 0.25 against anchor B 0.32 (past the 20 percent tolerance); first mover #769 (d914bace7), cleared by rpg-designer's ruling of 2026-10-31; re-anchor waits on the groups, churn and retention fixes. The entry cannot bound the value: the ticket re-measures at close and reports any further drift. Re-dated 2026-11-29 to 2026-12-13 (#715 7250856410): the re-anchor waits on the group, churn and retention fixes plus 3b; re-measure on a main with 3b merged. Grade drift only, not M1 HARD (#715 7186989213). Re-dated 2026-12-13 to 2026-12-31 (#1045 7436251301 item 5, 7436473131)."
+    note: "measured on de5a223ca: WORLD 0.25 against anchor B 0.32 (past the 20 percent tolerance); first mover #769 (d914bace7), cleared by rpg-designer's ruling of 2026-10-31; re-anchor waits on the groups, churn and retention fixes. The entry cannot bound the value: the ticket re-measures at close and reports any further drift. Re-dated 2026-11-29 to 2026-12-13 (#715 7250856410): the re-anchor waits on the group, churn and retention fixes plus 3b; re-measure on a main with 3b merged. Grade drift only, not M1 HARD (#715 7186989213). Re-dated 2026-12-13 to 2026-12-31 (#1045 7436251301 item 5, 7436473131). Escorts head 4b2170703 (gate re-run seal caafc350, #1045 7453086617): WORLD 0.18 against anchor B 0.32, red on both main d9e144669 and the escorts head; owner kept by rpg-planner ruling #1045 7453327418 row 4 (owner #1045 <OWNER-ID>)."
   - match: "tests.unit.worldassembly.test_corpus_diversity::test_urban_political_seed123_1000t_social_economy_grade_stability"
     ticket: TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED
     owner: rpg-planner
@@ -142,3 +142,10 @@ known_reds:
     expires_on: "2026-12-31"
     kind: broken
     note: "owner answer #1045 7417469589 item 3: road-moved scores from the caravan road fix, owned as a known red until re-measured; COMBAT main 0.2589, branch 0.2866, anchor 0.2308; NARRATIVE main 2.051, branch 2.250, anchor 1.865 (S9 #1045 7416705302); the change is caravan PR #1068 (TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION)"
+  - match: "tests.unit.worldassembly.test_corpus_diversity::test_frontier_living_world_seed42_200t_social_grade_stability"
+    ticket: TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES
+    owner: testing-planner
+    added_on: "2026-12-06"
+    expires_on: "2026-12-31"
+    kind: broken
+    note: "newly red on the escorts head 4b2170703 (gate re-run seal caafc350, #1045 7453086617): SOCIAL S 76.48 against anchor S 57.315, 1 trial; main d9e144669 61.845 passes; a single-trial trajectory flip, owned by the spread ticket per rpg-planner ruling #1045 7453327418 row 3 (owner #1045 <OWNER-ID>)"
```
- **Removed lines:** only 3, the replaced HERO `ticket:` and note lines and the replaced probe note line.
- **The pin at test_slow_regression_report.py:248 is a test-expectation change.** It renames the asserted owning ticket only; the kind and expiry are still asserted.
- **(a) needs no pin:** it is not in the 11-23 pin list. Its ticket file reached main through #1074.

## 6. The 16 anchored keys on these worlds with no corpus test
They may move, and were not measured:
- urban_political_seed42_500t
- urban_political_seed456_500t
- urban_political_seed456_1000t
- frontier_extended_seed456_200t
- frontier_living_world_seed456_200t
- crowded_frontier_seed42_200t
- crowded_frontier_seed123_200t
- crowded_frontier_seed456_200t
- frontier_marches_seed123_200t
- frontier_marches_seed456_200t
- urban_political_seed42_2000t
- generated_frontier_3_42_seed42_200t
- generated_frontier_3_42_seed456_200t
- generated_frontier_3_42_seed42_1000t
- urban_political_selfmodel_execution_probe_seed42_200t
- simq_scale_stress_seed42_seed42_200t

The list comes from /home/vboxuser/hc-caravan/anchor_lists.py (output anchor_lists.txt). **The first scheduled slow run on main after the merge reports them; any UNOWNED row is filed then.**

## 7. impl-1's tables and ticket text
### 7.1 The 11 corpus grade tests, before vs after
- Verbatim from the moved-baselines table, cfffc188, §1. One trial per arm; each verdict is the test's own.
- **Owner-column note (mine):** that column is as at d9e144669. At the head 31fa9b542 the owners are:
  - FE42, GF123, PROBE: SIMQ-ANCHOR-REDS-SINCE-V1 (broken, 12-31);
  - FE123: RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK (broken, 12-31);
  - URB42, FLW123, URB123: RE-MEASURE (broken, 12-31);
  - FLW42: SINGLE-TRIAL-200T (broken, 12-31; hunk (a));
  - URB42K: SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED;
  - URB123C: DANGER-CONCERN;
  - FM42: none (passes);
  - HERO, not a caravan world: DANGER-CONCERN (hunk (c)).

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

### 7.2 The escorts ticket's close text
- drafts/rpg-implementer-ubuntu-escort-ticket-summary-draft-v4-2026-12-06.md, sha256 `14257d184c5c3cadc562b3626d6e76e8dda15f931b033f679e028165acbae9d9`. It supersedes v3 d333d480; the change is post-merge facts only.
- It covers Problem, Approach, Revert Path, Test Summary, Files Changed and Completion Summary.
- It is written at close, after the yes.

### 7.3 The RE-MEASURE ticket's AC3 note
- drafts/rpg-implementer-ubuntu-escort-remeasure-ticket-ac3-note-2026-12-06.md, sha256 `d4c8a5ffa2f528a98defb57bbfd7d2b2bff9ac3b4960adcd26e5aef1a543887e`. The edits are exact before/after.
- AC3 is recorded as observed: the r5 contract-volume table, cause not attributed, no trace (ruling 7453327418).
- The ticket stays OPEN in todos/ and keeps its 2 entries.

## 8. Not in this ask
- No re-anchor; Brief A's yes 7441616415 is spent.
- No known-red retirement.
- No push or PR before the yes. Push needs lead's S10 record naming the final head; merge stays the owner's.
