---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD
phase: done
date: 2026-12-04
tags: []
---

# TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD

## Title
Caravan escorts are drawn onto goblin-camp and mine tiles inside the road's rectangle, so 5 of 30 still die early after the road hazard goes to 0

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner as the follow-up to TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION (owner (a) #1045 7410095274 item 2; the order is in a pending owner ask, caravan_spawn_tile_method_owner_ask.md, 0edf149f).

The compiler draws a population's spawn tiles from its spawn region's full bounds (compiler.py:709-712). The caravan's region is bandit_road (the merchant_caravan recipe's preferred_regions[0], trade_road → bandit_road). Where goblin_camp (crowded, frontier) or old_mine (frontier) win over bandit_road, an escort spawns in that region: goblin_camp drains 30 per tick, so it dies at t3-t5, even with the road at hazard 0 (lane B: strip read 94bc73bb and trace 7dc98309, executed). 5 of 30 gate-cell escorts are affected: 4 on goblin_camp tiles (crowded and frontier s45 id 20 and s46 id 21, gone at t3-t5) and 1 on an old_mine tile (frontier_living_world s43 id 20 at (44, 60), 20 per tick, gone at t5; old_mine keeps its hazard after the road goes to 0).

rpg-designer (drafts d709a6a3) rules out changing region precedence, because a camp-spawned body belongs to its camp. Fix the draw, not who owns the tile.

## Scope
Per rpg-designer's method pick (pending) and lane B's inspection:
- (data) a small road region the caravan spawns in, clear of the overlaps (with its intended semantics named), and the recipe pointed at it; or
- (code) spawns land only on tiles that resolve to the spawn region, with a pre-registered compile-only read in which only the misplaced escorts may move. Anything else moving is a stop.

## Out of Scope
Region precedence changes. The drain rule (TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN).

## Acceptance Criteria
1. No gate-cell escort spawns on a tile that resolves to a region other than its own (executed read).
2. Only the bodies the chosen method names move, shown by a compile-only read.
3. Any moved gate baseline is its own owner ask with measured numbers.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN.

## Related Docs
docs/guidelines/intentional_divergences.md 2.30.

## Related Stored Artifacts
The caravan-guard investigation (rpg-caravan-guard-losses).

## Related Code Areas
src/worldbuilding/compiler.py; src/worldbuilding/resolver.py; data/content/entities/populations.yaml; data/worlds modules

## Assumptions / Open Questions
rpg-designer's route ruling (drafts 9ea2b079): a data waystation region, trade_road_waystation (a small hazard-free caravan stop on the trade road where caravans form up and rest; not a safe zone, since bandits may attack there), registered in the catalog and pointed from trade_road's preferred_regions. A pre-registered compile-only read accepts only if exactly the 4 caravan bodies change their t0 region, each to the waystation; anything else is a stop. F2-b (spawn only on own-region tiles) is a corpus-wide world rule needing a per-overlap audit, kept as a note, not this fix. The owner rules on the order (ask 0edf149f).

## Durable state, lifecycle and clocks
None expected.

## Problem
The compiler draws a population's spawn tiles from its spawn region's whole bounding box. The caravan (merchant_caravan, spawn region bandit_road) therefore spawned on tiles that region precedence gives to other regions: 9 of the 30 gate-cell escorts (3 gate worlds x seeds 42-46, 2 escorts each): 5 on hazardous tiles (4 on goblin_camp, 1 on old_mine), which still died at t3-t5 after bandit_road's hazard went to 0, and 4 on trading_hometown tiles (hazard 0, so they did not die early). The same draw put caravan merchants and bandit scouts off their region as well; those are not changed.

## Approach
Data fix, owner method #1045 7411276599 (a), rpg-designer route 9ea2b079: a new region trade_road_waystation, a hazard-free 30x2 caravan stop (grid_bounds [40,58,69,59]) wholly inside bandit_road, overlapping no other region in any of the 7 composing worlds, registered in the catalog; merchant_caravan's preferred_regions now point at it. All 4 caravan bodies per world spawn there. No code, no precedence change (the waystation wins its tiles by containment; no other region's order moved).

## Revert Path
Revert the fix commit 4b2170703: it restores the three data files (module, populations.yaml, runtime_regions.yaml), the 35 resolved files, the 7 world_compile_report.json and corpus_registry.yaml together. Reverting only some of them leaves the freshness and corpus-registry tests red. The test-expectation line (ask B) and the two docs revert with the PR. The later commits revert with it: 591efab01 (the known-red hunks), 31fa9b542 (their text fixes), cda82b0a1 (the owner answer id filled in), deeb2335d (the coverage line) and 0ccc09cba (the two docs). The known-red edits (tools/test_architecture/slow_known_reds.yaml and the pin) revert with the PR; revert the hunks and the pin together, or the pin test goes red.

## Implementation Notes
Hand-orchestrated close. Commits on the branch after the merge of main (1b8557b1b): 591efab01 hunks (a), (c), (d); 31fa9b542 text fixes from u24's check (HERO row 6 and note, (a) row 3); cda82b0a1 owner id; deeb2335d coverage line; 0ccc09cba docs. The RE-MEASURE ticket got its AC3 note, Assumptions sentence and Implementation Notes table (ticket-only edit; it stays open in todos/).

## Test Summary
- Frozen compile-only check, 7 worlds x seeds 42-46 (35 cells), before.json vs after.json (read_cells.py a44c4cbe, check_cells.py c2a0867b, frozen before the edit; checked on seeds 42-46 only): 140 caravan bodies (4 per cell) start in trade_road_waystation; 0 other bodies moved (tile or owner); resource nodes and buildings unchanged; the other regions' order unchanged; gate-cell escorts off their own region 9 -> 0 (AC1, executed). The state hash moved in 35 of 35 cells.
- tests/unit/worldassembly 182 passed; tests/unit/worldbuilding 436 passed; tests/static, architecture, docs, integrity 571 passed; tests/integration/worldassembly 111 passed (after the 7 compile reports were regenerated: 7 failed before); tests/tools/test_corpus_registry.py 12 passed after the generated registry was regenerated.
- Was red until ask B: tests/integration/content/test_resource_region_coverage_corpus.py::test_no_entity_of_any_role_spawns_in_an_unresolved_region_corpus_wide (14 entries: caravan merchant and guard x 7 worlds) needed trade_road_waystation in _ACCEPTED_ZERO_CONTENT_REGIONS (measured: 0 resource nodes, 0 buildings, 0 non-caravan bodies in the region). The line is added (owner yes #1045 7457466703) and the file passes (2 passed). tests/unit/tools/test_slow_regression_report.py: 67 passed with the pin at :248.
- Gate re-run, GO #1045 7452941874, seal /data/vboxuser/gate-rerun/out/SHA256SUMS sha256 caafc350436153e911853e881fd8a6d9b4f4996bf2e584c2117aa287616d2555 (STATUS OK, 18 arms, preflight 0 FAIL of 38), kit head 79385129a, rerun.md sha256 e9b58691654ce82c8e24e701b5673a631edac8c1c317e100c9ef26459b15db78; before d9e144669 (5 arms reused from the sealed r5, seal ddce215b), after 4b2170703. The 11 corpus grade tests that read a 7-world anchor: before 3 PASS / 8 FAIL, after 7 PASS / 4 FAIL (GF123, FE123, FLW42, PROBE); one test (FLW42) moved from PASS to FAIL. One trial per arm; the per-test table is in the moved-baselines draft (sha256 cfffc188...). Population test (floors only): PASS, margins 7.6 to 28.2 alive over its floors. No anchor was changed or proposed.
- No re-anchor. Ruling #1045 7453327418 (u24 rpg-planner): no re-anchor from these single-trial numbers (moving 4 bodies at t0 flips 7 of 11 single-trial verdicts); no known-red entry is retired on a single-trial pass, including urban s123 500t COGNITION; the 5 tests that pass after the fix keep their entries until their own ticket closes or 2026-12-31. A row red on both trees in the same direction is not sensitivity (FE123 PROGRESSION stays under the levelling-pace ticket).
- 16 anchored keys on these worlds have no corpus test and may move (anchor_lists.py; read only through local data/calibration reports, absent in CI). The first scheduled slow run on main after the merge reports them, and any UNOWNED row is filed then. No runs were added for them.
- Known-red changes in this PR, ruled; u24's four-corpus-reds PR merged as #1074 (9fd712371), this branch merged it at 1b8557b1b (never rebased), the hunks are commit 591efab01; approved by the owner: (a) a new entry for frontier_living_world s42 200t SOCIAL (test_frontier_living_world_seed42_200t_social_grade_stability): kind broken, owner testing-planner, ticket TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES, expires 2026-12-31; (b) no retirements; (c) hero_guild_routing s42 1000t COGNITION moves from TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE to TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS, which also changes the pin at tests/unit/tools/test_slow_regression_report.py:248 (a test expectation); (d) IN: one sentence is appended, with a leading space, to the end of the note string of the urban_political_selfmodel_probe s42 200t entry in tools/test_architecture/slow_known_reds.yaml (after "...7436473131)." and before the closing quote; the anchor occurs once, at line 67 on 9fd712371, re-checked after the merge; text from lead-u24-testing-planner-escorts-known-red-hunk-d-2026-12-06.md, sha256 ca708bc87d862c70be8aefafeb4b6a4b4d5234b12b7191567d2ab3030a5857e7; its <OWNER-ID> stays a placeholder until the owner answers); (a) needs no pin change (it is not in the 11-23 pin list); (b) is 12f592c2 verbatim; the yaml for (a) and the (c) ticket and pin lines were drafted by rpg-planner-ubuntu from 12f592c2's prose and the ruling, for u24 testing-planner's review. The ticket file TCK-20261206-SINGLE-TRIAL-... arrived on main via #1074 and does not ride in this PR, so entry (a) cites a ticket already on main.
- Owner yes on package v2: #1045 7457466703 ("Yes, all of it": the data fix, the 35 moved state hashes, the coverage line, the two doc edits in full, hunks (a), (c), (d) with the pin, no retirements, no anchor changes).

## Files Changed
data/content/world_modules/bandit_road_trade_pressure.yaml; data/content/entities/populations.yaml; data/content/world/runtime_regions.yaml; data/worlds/{crowded_frontier, frontier_extended, frontier_living_world, frontier_marches, generated_frontier_3_42, simq_scale_stress_seed42, urban_political}/{resolved/ x5, world_compile_report.json}; config/simulation_quality/corpus_registry.yaml (generated); tools/rpg_measure/gate_rerun_{spy.py, summary.py, launch.sh, manifest.json} and tests/tools/test_gate_rerun_kit.py (evidence kit); agent-working/tickets/todos/TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED.md (AC3 and notes only; stays open); owner yes #1045 7457466703: tests/integration/content/test_resource_region_coverage_corpus.py (1 allowlist line), docs/engine/known_limitations.md 1.7, docs/guidelines/intentional_divergences.md 2.30, and the known-red hunks (tools/test_architecture/slow_known_reds.yaml and the pin at tests/unit/tools/test_slow_regression_report.py:248, owner id filled in at cda82b0a1).

## Completion Summary
Fixed for the 9 escorts: the 5 the owner saw (4 on goblin_camp, 1 on old_mine) and 4 more on trading_hometown tiles at hazard 0. The caravan now spawns in a hazard-free, road-owned waystation; by the executed compile-only check no gate-cell escort starts on another region's tile and nothing else moved.
- AC1 met (executed read, 9 -> 0). AC2 met (exactly the 140 caravan bodies change their start region, each to the waystation; 0 other bodies, resources or buildings move). AC3: the moved baselines and state hashes are listed with measured numbers in the owner ask; no baseline was re-anchored.
- Limits: the strip was chosen and checked on seeds 42-46 only. The other off-region bodies corpus-wide (238 of 1870 in the 35-cell read: merchants and scouts of other populations among them) are untouched; a corpus-wide own-region spawn rule needs a per-overlap audit (F2-b, a note, not this fix). danger_level 1 on the catalog entry is the implementer's pick for the designer to confirm (no runtime reader found). The gate re-run is one trial per arm, so none of its numbers is an anchor.
- No re-anchor, no retirement, no trace: the cause of the urban contract-volume drop is recorded as observed on the RE-MEASURE ticket and not attributed (ruling #1045 7453327418). That ticket stays open until a multi-trial read or 2026-12-31.
- Follow-ups already filed: TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED (re-measure and re-anchor under its own owner asks), TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS (its URB123C test now reads no-data; see the moved-baselines draft, section 2).
- Owner yes: #1045 7457466703 covers the fix, the moved state hashes, the coverage line, the docs and the known-red hunks.
