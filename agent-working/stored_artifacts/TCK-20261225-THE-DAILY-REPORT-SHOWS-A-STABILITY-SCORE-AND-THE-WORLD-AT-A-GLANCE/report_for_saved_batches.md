---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE
date: 2026-12-25
tags: [testing]
---

<!-- daily-world-report -->
# Daily world review: 2026-12-25

**In short:** nothing broke. The stability score is 49 of 100 (last: 44), so far for living things only; births do not make up for deaths. More townspeople lived than last time, but small plant eaters, orcs and goblins nearly die out, most of the townspeople who die do so on day 1, and many spiders, orcs and wolves live for a day or more without a single meal.

## 1. What changed

| | What | Last → now | Your answer |
|---|---|---|---|
| 🔴 **1** | More bodies starve, none with food within 20 tiles when they began to starve | 4 → 13 | `1 watch`, `1 investigate` or `1 fine` |
| 🟠 **2** | `hero_guild_routing` loses its whole town in both runs | new world, 0 of 16 left | `2 watch`, `2 investigate` or `2 fine` |
| 🟢 | Fewer deaths from hazards; may be related: #1304 | 172 → 121 |  |
| ⚪ | More townspeople left; single runs swing a lot, so this may be chance | 190 → 230 of 396 | |

<details><summary>More about items 1 and 2</summary>

**1. More deaths from starvation.**

- **What:** 13 now, 4 last time, over the 22 runs both batches have
- **Where:** rose in 7 of 22 runs: `crowded_frontier`, `frontier_marches`, `generated_frontier_3_42`, `highland_traverse` and 2 more worlds
- **Meals:** 10 of 13 starved bodies never ate a meal
- **When each began to starve:** 4 knew a way to eat and 9 knew none. Of those 9: 0 had food within 20 tiles, 6 had none that near but a way possible in principle, 3 had neither
- **Example:** `crowded_frontier` seed 43, goblin 22 last ate at tick 929; when it began to starve at tick 1551 it knew no way to eat and there was no food within 20 tiles; possible in principle: inn meal, foraging, buying, work for food; it died at tick 3323
- **Related merges:** none found by title among 26
- **Confidence:** low: fewer than 5 earlier batches, so the normal swing is not known
- **Explanation:** not explained yet

**2. `hero_guild_routing` ends with no town left in every run (first time in the batch, no comparison).**

- **What:** seed 42: 0 of 16 left; seed 43: 0 of 16 left
- **Who:** seed 42: most by undead (15 of 16); seed 43: most by goblin (15 of 16)
- **Related merges:** none can be named, there is no earlier run
- **Confidence:** medium: it shows in every run of the world; whether it is wrong is a design question
- **Explanation:** not explained yet

**3. Fewer deaths from hazards (a gain).**

- **What:** 121 now, 172 last time, over the 22 runs both batches have
- **Where:** fell in 12 of 22 runs: `crowded_frontier`, `frontier_living_world`, `frontier_marches`, `generated_frontier_3_42` and 3 more worlds
- **May be related:** #1304 world: Terrain hazard drain kills a non-immune body within seconds, not over a campaign: set its scale and cadence…
- **Confidence:** low: fewer than 5 earlier batches, so the normal swing is not known

</details>

## 2. World stability score

**49 of 100** (last: 44). 100 means the world lost nothing it cannot get back. The score has two halves of equal weight. **Land and towns is not recorded yet (–), so today's score is Life only.**

| Half | What is scored | Why it is hard to undo | Last → now |
|---|---|---|---|
| **Life** | **Creatures left** | Few and far apart, they may not find a mate; undead and spirits never breed | 42 → **44** |
|  | **Replacement** (newcomers per death) | Below 100 the world shrinks until it is empty | 23 → **22** |
|  | **Kinds left** | A kind that died out does not come back by itself, except undead that rise from corpses | 60 → **70** |
|  | **Townspeople left** | Nothing sets out to settle an empty town again | 48 → **58** |
| **Land and towns** | **Resources** (what the land can still give) | Food emptied faster than it regrows starves everyone | – |
|  | **Livable land** (no more dangerous than at the start) | Much violence makes a region deadlier, and nothing lowers it again | – |
|  | **Working buildings** (shops, inns and others still open) | A closed one reopens only when its upkeep can be paid | – |

The part rows count all worlds together, so their average can differ a little from the score at the top.

| World | Score, last → now | Life | Land and towns | Weakest part |
|---|---|---|---|---|
| 🔴 `highland_traverse` | 4 → **13** | 13 | – | creatures left (3) |
| 🔴 `hero_guild_routing` | new → **22** | 22 | – | townspeople left (0) |
| 🔴 `crowded_frontier` | 39 → **37** | 37 | – | replacement (11) |
| 🟠 `frontier_living_world` | 38 → **42** | 42 | – | replacement (22) |
| 🟠 `generated_frontier_3_42` | 34 → **42** | 42 | – | replacement (27) |
| 🟠 `frontier_marches` | 36 → **44** | 44 | – | replacement (16) |
| 🟠 `resource_dense_basin` | 52 → **50** | 50 | – | replacement (5) |
| 🟠 `urban_political` | 64 → **54** | 54 | – | replacement (14) |
| 🟠 `frontier_extended` | 33 → **56** | 56 | – | replacement (22) |
| 🟠 `lifecycle_full_coverage_world` | 49 → **56** | 56 | – | replacement (23) |
| 🟠 `sandbox_world` | 65 → **66** | 66 | – | replacement (30) |
| 🟡 `swamp_border_world` | 74 → **84** | 84 | – | replacement and kinds left (75) |

🔴 below 40 · 🟠 40 to 69 · 🟡 70 to 89 · 🟢 90 or more.

**What it says:** replacement is the weakest part in 10 of the 12 worlds. Births do not come close to making up for deaths.

<details><summary>How the score works, and what it cannot tell yet</summary>

- Each part is 0 to 100. More than 100 counts as 100. **Life:** creatures, kinds and townspeople left after 3 days as a share of the start, and newcomers per 100 deaths. A half is the average of its parts, and a world's score is the average of its two halves, both runs added together. The score at the top is the average of the 11 worlds that both days have.
- **Land and towns**, once recorded: **resources** = what food places and material places can still give, as a share of the start, and the lower of the two counts; **livable land** = the share of the land whose danger has not grown since the start; **working buildings** = open buildings as a share of the start.
- When the second half is first recorded the score will jump for that reason alone. The report will say so on that day and show the Life half next to it, so days stay comparable.
- **Livable land** will probably stay near 100 in 3-day runs. It starts to matter in longer ones.
- Money, prices, weather and who owns a region are left out: they swing back. They belong in "World at a glance".
- **Generations** cannot be tested yet. A newborn needs 1,440 game days to grow up and a run lasts 3. A high score means "nothing is being lost for good in 3 days", not "this lasts for generations". The choice is being prepared in TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS.
- SimQ grades how rich and correct the behaviour is. This score asks only whether the world can go on.
- The parts, their equal weight and the colours are a first proposal.

</details>

## 3. World at a glance

<details><summary>Open for who survives, when they die, fighting and food</summary>

The same numbers every day, also when nothing changed. "Last" is the run of 2026-12-24. Both columns cover the 22 runs that both days have, so `hero_guild_routing` is left out.

### Who survives

| Kind | At start | Alive at the end, last → now | Died out in, last → now |
|---|---|---|---|
| Small plant eaters | 72 | 0 → **2** | 12 → **11** of 12 runs |
| Orcs | 60 | 9 → **7** | 8 → **7** of 12 |
| Goblins | 108 | 19 → **10** | 6 → **5** of 12 |
| Humans, bandits included | 444 | 192 → **231** | 5 → **1** of 22 |
| Wolves | 70 | 58 → **48** | 4 → **3** of 14 |
| Spiders | 50 | 32 → **35** | 2 → **1** of 10 |
| Undead | 48 | 41 → **36** | 0 → **0** of 8 |
| Lizardfolk | 32 | 19 → **14** | 0 → **1** of 4 |
| Elves | 6 | 0 → **2** | 2 → **0** of 2 |
| Spirits | 4 | 4 → **4** | 0 → **0** of 2 |

"Alive at the end" counts newcomers too, so it is not a pure survival rate.

### When they die

| | Day 1 | Day 2 | Day 3 |
|---|---|---|---|
| All deaths, last | 416 | 153 | 106 |
| All deaths, now | **369** | **158** | **118** |

Townspeople who died on day 1: 188 → **138** of 396.

### Fighting

| Who killed whom | Last → now |
|---|---|
| Humans killed humans (now: bandits killed 74 townspeople, townspeople killed 45 bandits) | 144 → **119** |
| Humans killed goblins | 55 → **55** |
| Goblins killed humans | 31 → **49** |
| Humans killed small plant eaters | 40 → **40** |
| Orcs killed humans | 23 → **29** |
| Wolves killed small plant eaters | 24 → **28** |

### Food

| Where meals came from | Last → now |
|---|---|
| Food they carried | 1,323 → **1,350** |
| Town (inn and services) | 943 → **1,190** |
| A dead body | 302 → **307** |

| Lived a day or more and never ate | Last → now |
|---|---|
| Spiders | 75 of 95 → **72 of 100** |
| Orcs | 31 of 44 → **32 of 46** |
| Wolves | 49 of 92 → **44 of 86** |
| Lizardfolk | 1 of 21 → **1 of 16** |
| Humans | 5 of 221 → **7 of 276** |
| Goblins | 0 of 52 → **1 of 50** |

### How different two runs of one world are

In **4 of 11** worlds the main cause of death differed between the two runs (last: 4 of 11). The number of townspeople left differed by **6** on average, and by up to **19**.

### Not measured yet

| Number | When |
|---|---|
| Level-ups and where experience came from | Recorded since #1359, not in this report yet |
| Time per goal, time with no goal, distance moved | After new recording is built |
| Different goals per creature | After new recording is built |
| Share of attacks that miss | Not recorded; only hits are |

</details>

## 4. History

| Day | Stability score | Life | Land and towns | Starved | Hazard deaths | Combat deaths |
|---|---|---|---|---|---|---|
| 12-24 | 44 | 44 | – | 4 | 172 | 456 |
| 12-25 | 49 | 49 | – | 13 | 121 | 468 |

One row per batch, over the runs it shares with the batch before it.

## 5. Can you trust this run?

- ✅ No crash, no people eating people, no broken hard rule, same result under both hash seeds.
- 12 worlds, 2 runs each, 3 game days. All 24 runs are complete.
- [Run 51674504298](https://github.com/rpg-sim-lab/rpg-based-simulation/actions/runs/51674504298) on main `d1641d699`, compared with [test run 51546643261](https://github.com/rpg-sim-lab/rpg-based-simulation/actions/runs/51546643261); 22 of 24 runs exist in both. 26 merges to game code or content lie between them.
- With only two comparable runs the normal day-to-day swing is not known, so small differences mean little.

<details><summary>Key numbers</summary>

Each run's numbers, in order: deaths from fighting, defeat, hazards, starvation; townspeople left; townspeople at the start.

```json
{"cells":{"crowded_frontier:42":[34,2,0,0,3,20],"crowded_frontier:43":[32,2,0,2,5,20],"frontier_extended:42":[36,3,5,0,9,20],"frontier_extended:43":[26,1,10,0,20,20],"frontier_living_world:42":[40,3,9,0,5,20],"frontier_living_world:43":[29,2,13,0,14,20],"frontier_marches:42":[46,4,10,1,7,20],"frontier_marches:43":[33,4,9,2,16,20],"generated_frontier_3_42:42":[39,1,6,0,0,21],"generated_frontier_3_42:43":[19,2,9,3,19,21],"hero_guild_routing:42":[20,2,3,0,0,16],"hero_guild_routing:43":[26,0,0,0,0,16],"highland_traverse:42":[2,0,17,0,0,13],"highland_traverse:43":[0,0,23,1,1,13],"lifecycle_full_coverage_world:42":[19,3,5,2,12,16],"lifecycle_full_coverage_world:43":[24,2,5,0,15,16],"resource_dense_basin:42":[7,2,0,0,12,13],"resource_dense_basin:43":[9,3,0,0,7,13],"sandbox_world:42":[7,1,0,0,12,13],"sandbox_world:43":[11,0,0,1,13,13],"swamp_border_world:42":[8,3,0,1,16,16],"swamp_border_world:43":[14,2,0,0,15,16],"urban_political:42":[18,2,0,0,13,26],"urban_political:43":[15,1,0,0,16,26]},"cols":["deaths:COMBAT","deaths:DEFEAT","deaths:HAZARD","deaths:STARVATION","town:left","town:start"],"history":{"combat":468,"day":"2026-12-25","hazard":121,"land":null,"life":49.468736237171214,"run":51674504298,"starved":13,"total":49.468736237171214},"items":[{"id":"deaths:STARVATION:up","n":1,"value":13},{"id":"town-lost:hero_guild_routing","n":2,"value":null},{"id":"deaths:HAZARD:down","n":3,"value":121}],"prs":[1329,1330,1318,1325,1322,1312,1323,1314,1316,1320,1313,1275,1310,1311,1308,1305,1304,1303,1289,1295,1296,1294,1278,1276,1291,1284],"run":51674504298,"sha":"d1641d699d4b3b5d3f3bb6415ffe5cb871cad988"}
```
</details>
