---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT
tags: []
---

# investigation: a starving body that knows no food

Written at close (2026-12-12) from the reads and runs made during the ticket; evidence labels say what was done.

## Why max hunger never killed (inspected)
By design. `starvation.py` death_ticks 6000: a full-health body dies about 6000 ticks after the starving line. Orc 37 (max hp 150) loses 1 hp every 40 ticks; 150 to 73 over 3100 ticks matches with no other drain. 5000-tick runs end first.

## Why the first build did nothing for the crowded orcs (inspected, fresh-eyes review of fd136b38f)
- The stronghold's nearest other region is a gap of 35 tiles; the ring gap is 10, so every extra ring was empty.
- A body without night sight failed the night probe at any reach.
Rulings: an empty hunger ring takes the nearest remaining region(s); from the night line such a body drops `starving_night_vision_steps` (1) instead of 2 rungs; night pull is raw + 0.75 x (pull - raw); `search_cells_max` 64 to 128.

## Measured (executed): base 7870ac2bf, head a36d7eec, seed 42, 5000 ticks
**SUPERSEDED (2026-12-12, #1093 7651419538):** head a36d7eec had the better night sight from the starving line, since removed. Do not cite these head numbers for the current code.

| night ticks at or above the starving line | crowded base -> head | frontier base -> head | urban |
|---|---|---|---|
| sleep | 0 -> 9 | 0 -> 0 | 0 -> 0 |
| search | 6252 -> 4105 | 5041 -> 4960 | 0 -> 0 |
| walking a way to eat | 7957 -> 6618 | 4335 -> 4335 | 1250 -> 1250 |
| moved | 1508 -> 2536 | 2636 -> 2619 | 138 -> 138 |
| search closed too dark | 5700 -> 0 | 0 -> 0 | 0 -> 0 |

V9 starving ticks: crowded 23404 -> 19725 (stuck bodies 7 -> 5), frontier meat group 18688 -> 18607 (10 -> 10), urban unchanged (1 -> 1). Starvation deaths 0 on both arms. F2 0. Evictions frontier 113 -> 0.

## Deaths (executed, read-only death spy; all four final hashes equal the measure's)
Crowded 19 -> 23, frontier 26 -> 27, none base-only.
- Crowded arms are identical up to tick 1904, where orc hunger reaches 95. Goblins 22 and 23 were killed by orc 38 (both already hurt); orc 34 by humans and goblins in town; human 8 by goblin 28 later (chain not traced). That orc 38 ate a goblin is inferred.
- Frontier arms are identical up to tick 4057, where a spider holds a 65th search mark (old cap 64). Spider 32 then walks to the corrupted spot at (124,20), where spiders 31, 33, 34 and 35 die on both arms. The widening and the night rule are not what moved it.
- One seed: paths, not rates.

## Not explained
The urban final hash moved while every night count is identical; no cause was traced. The night rule never opens a night search in frontier.

## Measured (executed): base 780e5d07b, head e7bb3d3d5, seed 42, 5000 ticks
The current code (night sight removed; #1109 eating fix on both sides). Three gate worlds, plain twin and spy run per cell, all hashes matched, no observer errors, F2 0. One seed: paths, not rates.

| | crowded base -> head | frontier base -> head | urban |
|---|---|---|---|
| body-ticks at 95+ | 23404 -> 20430 | 25937 -> 25856 | 2369 -> 2369 |
| night ticks at 95+, sleeping | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| night ticks at 95+, searching | 6252 -> 4173 | 5041 -> 4960 | 0 -> 0 |
| search closed too dark | 5700 -> 4172 | 0 -> 0 | 0 -> 0 |
| meals | 82 -> 88 | 94 -> 94 | 52 -> 52 |
| stuck bodies (V9) | 7 -> 6 | 10 -> 10 | 1 -> 1 |
| deaths | 19 -> 23 | 26 -> 27 | 20 -> 20 |
| starvation deaths | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| final hash | 5ad541a2 -> abb89f63 | f4db8374 -> 26868acd | 1a0d3c7d, same |

Orcs 34, 37, 38 (crowded), ticks 3000 to 4200: all start in the stronghold on both sides. Base: none leaves it, farthest 48 to 56 tiles. Head: they leave at 3728, 3669, 3684 and reach the goblin camp 134 to 158 tiles away (38 also crosses bandit_road). Orc 34 eats at 4117 and 4137; orc 37 eats at 4584; orc 38 never eats and ends at hp 9. Base orcs end the run at hp 73.

Weakened body-days per living body (day 1, day 2), base -> head: crowded orc 3.00, 0.25 -> 2.63, 0.08; goblin 2.82, 0.24 -> 2.33, 0.07; human unchanged. Frontier spider day 2 0.23 -> 0.20. Living at day 2 (crowded): goblin 4 -> 2, human 14 -> 13, orc 3 -> 2.

Extra deaths: crowded, all four on day 1 (ticks 2400 to 4799), all in combat: 2 goblins, 1 human, orc 34 (dead between 4501 and 4550). These files record no killer or victim id. Orc 34 targets goblin 30 at 4150 and goblin 28 at 4175 inside the camp, and all three orcs lose hp there from about 4050, so an orc raid on the camp is consistent with the run but not proven for the goblin and human deaths. Frontier: one more spider dies to a hazard.

