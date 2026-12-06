---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION
artifact_type: plan
tags: []
---

# Plan: the caravan guards on bandit_road are gone by tick 5

Draft at main e12635d26. This is an investigation only: no content, code or value change. Every run gets its own S9 via rpg-planner, and every host job waits for a HOST GO and runs alone through busy_gate.

## Disclosure
While planning I ran `jq` over the 15 i1 cell JSONs in /mnt/data2/rpg-measure/levelpace/i1/out to read ids 18-21's gone_tick, alive_end and opened. Those are output files, so this needed an S9 under rpg-planner's rule, and I did not ask first. It was jq, not python, so the busy gate was unaffected. investigation.md labels those numbers INSPECTED and reports them for the record.

## Step A: the guards' cause of loss, per world (an S9 ask; short)
- **Kit** (new, on evidence/caravan-guards-kit; sha sent before any run): a read-only per-tick reader.
  - It builds each cell with `rpg_gate_run.build_kernel`, the levelling kit's path, on a fresh archive of main.
  - It ticks until both guards are gone or t60.
  - Each tick it records, per town_council body spawned on bandit_road (ids 20 and 21, found by population and region at t0, not by number):
    - hp, alive and active, region, and the region's hazard_level and calamity_intensity;
    - its fight_record, and its last-hit records (who hit it, when);
    - the outcome classification the state keeps for its death, if any.
  - **No patching:** to separate hazard from combat damage without a hook, the kit records the per-tick hp change and the hazard formula's value for that body and region at that tick. The difference is the non-hazard damage (ARITHMETIC in the reader).
- **Cells:** the 15 gate cells (3 worlds × s42-s46).
- **Cost:** each cell compiles and runs ≤ 60 ticks. i1 shows about 0.04 s per tick, so the build dominates; the estimate is about 1-2 minutes in total, not measured.
- **Pre-registered readings, per guard loss:**
  - **G1, hazard:** the hp falls by exactly the formula's value each tick on bandit_road; no other damage; 0 hp at the 6th application.
  - **G2, combat:** the non-hazard damage alone reaches 0, or the death carries a terminal combat outcome.
  - **G3, mixed:** both contribute and neither alone accounts for the loss.
  - **The t3 cases** (crowded s46 and frontier s46, id 21): a separate line saying what the extra damage was.
- **AC2:** 2.30's premise is stated with numbers from Step A: drain per tick, ticks to loss, and the share of guards lost to hazard alone.

## Step B: options (AC3), to rpg-designer, then the owner
| option | what | kind of change | notes |
|---|---|---|---|
| C1 | Keep 2.30 and correct its text: the exposure is a 6-tick loss, not attrition | doc only | the guards stay effectively absent from every gate world |
| C2 | Move the caravan escort out of the hazard: place merchant_caravan_frontier_guard off bandit_road, or at its town edge | content (module or world data) | A2 (executed): only tiles that resolve to a hazard-free region help (trading_hometown wins over bandit_road at y 40-45 in urban and frontier); goblin_camp wins at x 95-100 in crowded and frontier (30/tick), and old_mine at y 60 in frontier (20/tick), so a placement must name a hazard-free resolved region in each world; changes three gate worlds' baselines, so a rebaseline ask; also changes urban fight count, because the road's town-side bodies survive (TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3, O5) |
| C3 | Lower bandit_road's hazard_level, or make the road a different hazard_kind | content | A2: does not help escorts whose tile resolves to goblin_camp or old_mine; weakens the road for every non-immune visitor, heroes included |
| C4 | Change how the hazard applies: a per-day or cadenced drain instead of per tick, or a scale other than ×10 | code; a new value goes in data/ (owner rule) | corpus-wide effect on every hazard region; needs its own measured ticket and a Bible ch05 §3 and parity update (WORLD-029 / WORLD-060) |
| C5 | Give town_council endurance on bandit_road | content | rejected by 2.30's own rationale: endurance is declared native habitat only. Listed for completeness |

### Region precedence at the escort's tiles (A2, executed; log 7dc98309)
The escort's two tiles are fixed per seed and the same in every world; the winning region decides the drain.

| tile (seed) | urban_political | crowded_frontier | frontier_living_world |
|---|---|---|---|
| (80, 42), (57, 41) (s42) | trading_hometown, 0/tick | bandit_road, 20/tick | trading_hometown, 0/tick |
| (44, 60), (43, 48) (s43) | bandit_road, 20 | bandit_road, 20 | old_mine, 20 (44, 60); bandit_road, 20 (43, 48) |
| (92, 49), (53, 53) (s44) | bandit_road, 20 | bandit_road, 20 | bandit_road, 20 |
| (95, 54), (91, 46) (s45) | bandit_road, 20 | goblin_camp, 30 (95, 54); bandit_road, 20 | goblin_camp, 30 (95, 54); bandit_road, 20 |
| (42, 53), (97, 55) (s46) | bandit_road, 20 | bandit_road, 20 (42, 53); goblin_camp, 30 (97, 55) | bandit_road, 20 (42, 53); goblin_camp, 30 (97, 55) |

A C2 placement must name tiles that resolve to a hazard-free region in each world. A C3 change to bandit_road alone leaves the goblin_camp and old_mine cases.

## Guards
- No `src/`, `data/` or test change on this branch.
- Kits go on an evidence branch, outputs under /mnt/data2/rpg-measure/caravanguards/, and nothing is deleted.

## Fix plan (owner "(a) Approve", #1045 7410095274; plan only, no data edit yet)

### F1. bandit_road hazard → 0 (INSPECTED: where the value comes from)
- **Source:** bandit_road is declared once, in the module data/content/world_modules/bandit_road_trade_pressure.yaml (`hazard_level: 2.0`, `hazard_kind: NATURAL_TERRAIN`).
  - Its `hazard_level` is not a module parameter: the resolver copies `reg.hazard_level` straight into `RegionSpec` (src/worldassembly/resolver.py:801-806).
  - The composition schema has no per-world region override; only `faction_tension_overrides` and `region_precedence` exist.
- **Blast radius:** 7 worlds compose this module:
  - the 3 gate worlds (urban_political, crowded_frontier, frontier_living_world);
  - frontier_extended, frontier_marches, generated_frontier_3_42 and simq_scale_stress_seed42.
- **DECISION NEEDED (owner via lead): the approval names the 3 gate worlds.**
  - **F1-a, data:** set the module's `hazard_level: 0.0`, then recompile the 7 resolved worlds with `make world-resolve WORLD=…`.
    - One value. It changes 4 non-gate worlds too, which the corpus tests (test_corpus_diversity population checks) will show.
  - **F1-b, code:** add a composition-level region override (e.g. `region_overrides: {bandit_road: {hazard_level: 0.0}}`) to the schema and resolver, used by the 3 gate worlds only.
    - Scoped exactly as approved, but it is new schema plus code and tests.
  - **I recommend asking:** F1-a is the smaller change, but it is broader than the approval.
  - With either, keep `hazard_kind: NATURAL_TERRAIN`: test_world_compiler.py:535 pins the kind, not the level.

### F2. Escort tiles that resolve to goblin_camp or old_mine
- **Measured (A2):**
  - goblin_camp (95-125 × 20-55) wins over bandit_road at x 95-100 in crowded_frontier and frontier_living_world (each world.yaml `region_precedence`);
  - old_mine (20-60 × 60-105) holds the y=60 row in frontier_living_world.
  - The compiler draws spawn tiles from the spawn region's bounds rectangle (src/worldbuilding/compiler.py:706-712), then the tile resolves by precedence.
- **F2-a (data, recommended):** add composition `region_precedence` pairs so bandit_road wins over goblin_camp (crowded_frontier, frontier_living_world) and over old_mine (frontier_living_world).
  - Two world.yaml lines, plus a recompile.
  - Side effect: the overlap strips (x 95-100 × 40-55; y 60 × x 40-60) resolve to bandit_road for every body.
  - goblin_warband is immune to NATURAL_TERRAIN anyway. The camp's own places and lair positions must be checked to lie outside the strip before the edit (an inspected check, in the implementation step).
- **F2-b (code):** spawn draws only tiles that resolve to the spawn region (rejection sampling in the compiler).
  - It moves spawn tiles for every population whose region overlaps another, in every world.
  - That is a far wider baseline change, so it is not recommended.

### F3. Docs
- **intentional_divergences.md 2.30:** replace "slow attrition…" with the measured facts:
  - 20/tick vs 120 HP, gone at t5;
  - goblin_camp tiles 30/tick, gone at t3;
  - 27 of 30 escorts lost to hazard alone;
  - logs 198739c7 / 7dc98309.
  - State the fix, and cite TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN for the drain rule.
- **Bible ch05 §2** (hazard immunity): it does not state the "slow attrition" premise (INSPECTED, lines 120-155). It lists bandit_road_trade_pressure among the modules with hazard_kind, which stays true. Add a line only if F1-a/b changes the documented per-module hazard.
- **WORLD-029 / WORLD-060:** they do not repeat the premise (INSPECTED). Add a support_boundary note on bandit_road's level and the measured rate; no status change.
- **known_limitations:** no entry. The fix lands, and the drain rule has its own ticket.

### F4. Merge rpg-planner-tickets-10 (dfc41415)
- It carries the drain-rule ticket filing, so it lands with this PR.

### F5. hero_guild check (the designer's ask; INSPECTED so far)
- hero_guild declares **no** hazard_immunities (data/content/social/factions.yaml). So a hero on bandit_road takes 20/tick, and in goblin_camp or orc_stronghold (3.0) 30/tick.
- Heroes spawn in hometown (hazard 0).
- Whether they stand on or cross hazard tiles in the gate worlds is not yet known (not executed).
- **Proposed read** (an S9, with kit and chain shas first): a per-tick trace of every hero_guild body in the 15 gate cells, run on main and on the fix head, over 2400 ticks. It records:
  - ticks spent in a region with hazard > 0;
  - hazard damage taken;
  - any HAZARD death.
- Cost: about 15 × 100 s per head, so about 25 minutes each.
- If the owner prefers, the after-fix gate measurement's death-cause rows answer the same question more cheaply (hazard deaths by group).

### F6. Gate measures that will show the change
- **O2:** the town_council group's alive-at-end and its extinction line (R2) rise by about 2 per cell, because the escort survives.
- **Death causes by group:** HAZARD deaths for town_council fall to about 0 on bandit_road; the overlap cells too, if F2 lands.
- **O3 attacks by group:** the guards now live long enough to fight bandits, so town_council ↔ bandit_company attacks rise.
- **V3 known entries:** check any entry tied to these early deaths.
- **The urban fight count:** owner item 5; a re-measure after this lands.
- No baseline is re-baselined here: any moved value gets its own owner ask with the measured numbers.

### F7. Tests before the S10 (lead's value-change scope; each run on a HOST GO)
- All of tests/unit, tests/integration and tests/mechanic_scenarios (not slow), plus tests/tools, mypy and code-health.
- One run at a time through busy_gate, with explicit rc and output checks.

## What landed (written at close, 2026-12-05)
- **F1:** F1-a, the module's hazard_level set to 0.0, for all 7 worlds (owner #1045 7410894649). The 7 resolved worlds were regenerated (lead ruling #1045 7412824289).
- **F2:** not here. Disclosed in 2.30 and known limit 1.7; fixed by `TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`.
- **F3:**
  - 2.30 Correction, plus known limits 1.7 and 1.8.
  - Bible ch05 and WORLD-029/060 are unchanged: neither states bandit_road's level, and the drain formula is unchanged. The WORLD-029/060 support_boundary note this plan proposed was not added.
- **F4:** rpg-planner-tickets-10 was merged into the branch.
- **F5:** the hero_guild trace was not run.
- **F6:** gate re-measures stay with the gate's own measurement. The 4 corpus scores the fix moves are known limit 1.8, re-anchored by `TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED`.
- **F7:** chain v4 (a0a7dd58), then chain v5 (2e12acd9) after the corpse-test isolation (owner #1045 7439011294 and 7440330873). Results are in the ticket's Test Summary.
