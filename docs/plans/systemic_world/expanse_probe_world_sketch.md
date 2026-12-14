---
status: active
layer: world
authority: P2
audience: agent
tags: []
last_verified: "2026-12-14"
---

# Expanse probe world: a paper sketch (after milestone 1)

Author: rpg-designer, 2026-12-14. DRAFT v1, paper only. Asked by lead-planner-u24 under owner direction #1093 7685569519 ("bigger
worlds after M1": one large expanse probe world, measured on the GitHub Actions stages of 7676027195). Nothing was run, no host time
was used, and no src or data file was changed. Facts about today's worlds were read at origin/main f18814fbc (INSPECTED, not executed).

Owner rules this sketch follows:
- fun, diversity, unpredictability and richness over realism (#1045 7572628217);
- kinds differ only by natural traits (decision 42; owner 11-22, no person class);
- fantasy kinds have their own origins (undead rise from graves and battlefields, spirits from sacred places);
- day/night is a factor on scores, with no world-specific branches (#1093 7651559173).

## 1. Why this probe

| Problem today | Where it shows | What the expanse world changes |
|---|---|---|
| Raids are not journeys | crowded_frontier: the orc stronghold ([160,60]-[200,100]) is about 120-170 tiles from the hometown ([10,10]-[40,40]); at 1 tile a tick that is under 0.1 of a day. Wipe-outs on day 0 (1 -> 3 of 12 cells after the day/night PR, #1093 7684748214; TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT) | Hostile homes are 220-540 tiles from a settlement, mostly over swamp or mountain (3-4x cost), so 660-920 tiles of open-ground effort. A raid costs most of a day, food and sleep, so it needs a reason and can fail on the way |
| About 0% ambition (owner, 12-07 review) | goal time is survival and roaming | Far places worth going to: ruins with loot, rare ore, a dragon hoard, bounties, price gaps between towns |
| Wilderness is a strip beside town | FLW wild regions all touch the towns | Wild zones with their own food chains, far enough from towns that they run on their own |

**What the world cannot do alone.** The 12-07 finding is mostly a cognition gap: there is no ambition model yet (cognition design B1). A
richer world gives targets, but the brain still has to choose them. So the probe measures both whether targets are *known* and whether
they are *taken* (§5). If it ran before B1, a near-zero ambition share would be expected, not a finding.

## 2. Size and population

Numbers for today's worlds are from `data/worlds/<world>/resolved/world.resolved.yaml`.

| | frontier_living_world | crowded_frontier | **expanse (proposed)** | **expanse-half (cheap arm)** |
|---|---|---|---|---|
| Map | 161 x 106 = 17,066 tiles | 201 x 101 = 20,301 | **640 x 400 = 256,000 (15x FLW)** | 480 x 300 = 144,000 (8.4x) |
| Regions | 10 | 7 | **about 24** | about 16 (drop the far-east cluster) |
| Bodies at start | 55 | 38 | **about 220 (4x)** | about 130 |
| Bodies per 1,000 tiles | 3.2 | 1.9 | 0.86 | 0.9 |
| Settlements and strongholds | 2 towns, 1 goblin camp | 1 town, goblin camp, orc stronghold | **5 settlements, 3 hostile homes** | 3 + 2 |
| Inns | 2, both in towns | 1 | **2 in towns + 3 on routes** | 2 + 2 |
| Longest hostile-home to town distance | about 120 | about 170 | **350-550** | 250-400 |

Why 640 x 400: walking is 1 tile a tick on open ground (move_cost 10, readiness speed 10), road 0.5x cost, forest 1.5x, swamp 3x,
mountain 4x, river 3x (`data/content/world/terrain.yaml`, D72). A day is 2,400 ticks and a body reaches the starving line about 1,900
ticks after eating. At 220-540 tiles, mostly over swamp, mountain or forest, one way is about 0.2-0.4 of a day, so a raid and its return cost 20-40 hunger
and 20-40 sleep debt. A raid then needs food, a camp or a night's rest on the way, which is the journey the owner asked for. Doubling
the map again would make most bodies starve between places before any ambition could matter.

## 3. Layout (x right, y down; rectangles [x0,y0,x1,y1])

**Settlements (people kinds; each has an inn unless noted)**
| Place | Kinds | Rect | Notes |
|---|---|---|---|
| Riverford | human | [40,160,100,220] | farm town by a river: inn, shop, smith, healer, hall, quest board |
| Highmarket | human, elf | [300,20,350,70] | trade town: inn, 2 shops, merchants' base |
| Stonehold | dwarf | [540,20,600,80] | mountain hold: smith, ore market, inn; reached by a pass |
| Fenwatch | lizardfolk | [280,320,330,370] | marsh village: no inn, a fishing and forage camp |
| Elf grove | elf | [140,40,180,80] | shares the sacred grove's rect (both inside Deepwood): the elves live among the spirits; no inn |

**Hostile homes (raid sources)**
| Place | Kinds | Rect | Distance to nearest settlement (Manhattan, rect to rect) |
|---|---|---|---|
| Redtusk stronghold | orc | [560,300,620,370] | Fenwatch about 230 (across marsh, 3x cost), Stonehold about 220 (mountain, 4x), Riverford about 540 |
| Goblin warrens | goblin | [180,300,230,350] | Riverford about 160, close to crowded_frontier's 170; goblins are weaker raiders, so a short raid stays possible on purpose, and the probe shows whether the day-0 wipe-out was about distance or about raider strength |
| Bandit camp | human (bandits) | [250,170,280,200] | sits on the Riverford-Highmarket road; ambush, not siege |

**Routes and route stops**
- Roads (0.5x cost): Riverford-Highmarket, Highmarket-Stonehold (through a mountain pass), Riverford-Fenwatch.
- Route stops: Crossroads inn [200,110,215,125]; Pass camp [450,50,465,65]; Ford camp [160,270,175,285].
- "Camp" is a rest place with no keeper: rest on the ground with a fire, no meal. If that needs a new building type, it is a
  v1 item (§6); v0 uses inns only.

**Wild zones (each with its own food chain)**
| Zone | Terrain | Life | Food chain |
|---|---|---|---|
| Deepwood | forest [100,20,260,140] | wolves (2 packs), small plant eaters, spiders | cover and berries -> plant eaters -> wolves and spiders |
| Mirefen | swamp [200,330,380,395] | slime, plant eaters, lizardfolk foragers | cover -> plant eaters; slime eats anything left |
| Barrowfield | ruin [380,150,470,240] | undead that rise from old graves | no food chain; undead hunt the living |
| Troll highlands | mountain [420,280,520,380] | trolls | trolls hunt plant eaters that cross the pass |
| Sacred grove | forest [140,40,180,80] | spirits | none; spirits need no food |
| Dragon peak | volcanic [600,150,635,220] | one dragonkin | hunts widely; the hoard is the richest loot |
| Sunken keep | ruin [340,220,370,250] | none at start | a dungeon with loot (dungeon_crawl / moon_cult_ruins modules) |

**Population (about 220).** Riverford 30 (workers, guards, smith, merchant, 3 heroes); Highmarket 25 (incl. 6 travelling merchants);
Stonehold 15 dwarves; Fenwatch 12 lizardfolk; elf grove 6; Redtusk 15 orcs; goblins 18; bandits 8; wolves 10; small plant eaters 40;
spiders 8; undead 12 (rising over time, not all at start); trolls 4; slime 8; spirits 4; dragonkin 1.

**Origins.** Undead come from Barrowfield's graves (and from bodies that die there), spirits from the sacred grove, slime from the marsh.
If no rising mechanism exists today, undead are placed at start and that is listed as a gap, not worked around.

## 4. Reasons for ambition (what makes a far place worth a trip)

| Reason | Where | Needs |
|---|---|---|
| Loot | Sunken keep, Barrowfield, dragon hoard | existing loot and quest content |
| Rare ore | silver and crystal only at Stonehold's mountains and the highlands | existing resource nodes, placed far from towns |
| Bounties | Riverford's board posts bounties on trolls, the dragon and the bandit camp | existing quest definitions, reward reserved at posting |
| Trade gaps | ore cheap at Stonehold, dear at Riverford; food the other way | per-town prices: possibly new (v1) |
| Raids for gain | orcs raid for food and loot, not on sight | raid motive from cognition, not a world rule |
| Escort work | merchants hire guards for the long road | probably new (v1) |

Each reason is world data the brain can read. None is a script that sends a body somewhere.

## 5. What the probe measures (four signals)

1. **Ambition share.** Share of goal time on non-survival goal classes (A2's 9 classes), per kind and per day. Beside it: far
   opportunities each body *knows* about against those it *pursued*. This separates "nothing to want" from "a brain that can't want".
2. **Raid outcomes.** Raids started, arrived, given up on the way (and why: hunger, sleep, an encounter), won and lost; deaths per side
   per day; settlements alive at days 1, 5 and 10. Day-0 deaths should be 0 in every cell.
3. **Ecology.** Per wild kind: alive at each day, starvation deaths, extinctions, prey regrowth. A zone that dies out by day 5 is a world
   defect to fix before reading signals 1 and 2.
4. **Cost.** Seconds per tick and peak memory against FLW on the same runner, plus world compile time. Fit them against tiles and
   bodies using the half-size arm. This feeds the Rust and scale decision, not an optimisation now (owner 11-30).

Run shape: 10 days (24,000 ticks), since a raid there and back spans days; 5 seeds; FLW as the control on the same runner. Each cell
must fit a GitHub-hosted runner's memory and 6-hour job limit. The half-size arm is the fallback if the full one does not.

## 6. Build stages

- **v0 (data only):** compose from existing world modules (frontier_village_core, trading_company_hub, orc_clan_territory,
  goblin_camp_conflict, scalable_bandit_camp, forest_deep_ecology, wolf_den_near_forest, undead_battlefield, mountain_pass,
  river_crossing, sunken_swamp_border, ruins_mystery_quest, forest_warden_grove) placed far apart, with terrain painted for the costs
  above. Paper-check the food chains from the numbers before building (owner 7651596373).
- **v1 (only if v0 shows a need):** a keeperless camp, per-town prices, escort hire. Each one is its own ticket and owner design
  question.

## 7. Main risks

1. **Memory and compile time.** Compile builds a Python dict entry per tile (`compiler.py`, terrain dict). 256k entries is about
   15x today's. If state is copied per tick, memory may grow faster than tiles.
2. **Values tuned for small worlds.** bed_reach 30 tiles, home_food_radius 10, search_cells_max 128 x 8-tile cells,
   search_region_rings_max 1 with a 10-tile gap. In a big world a body far from any region, food or bed may starve or collapse more
   than the design intends. These values need a paper pass before the probe, and any change is a design question.
3. **Empty space.** Long walks with nothing on them cost run time and make few events, so the world gets bigger but not richer. Routes
   need stops and encounters, and wild zones need to be dense inside their borders.
4. **The ambition gap is cognition, not world.** Without B1 the probe may read near 0% again. Read signal 1's "known vs pursued"
   split before blaming the world.
5. **Defects multiply with scale**, and rare events (a raid, a dragon kill) need several seeds to say anything. Five seeds may be
   too few for raid outcomes; report counts with their spread.
6. **Determinism and module overlap.** Composing many modules has already produced duplicate region ids
   (TCK-20260915-WORLDBUILDING-DUPLICATE-REGION-ID-ACROSS-MODULES). Validate the composed world before any run.

## 8. Open questions for the owner (when the probe is scheduled)

1. Full size (640 x 400) or the half-size arm first?
2. Should v0 wait for the ambition model (B1), or run before it as a baseline?
3. Are camps (rest with no keeper) and per-town prices wanted as v1 items?
