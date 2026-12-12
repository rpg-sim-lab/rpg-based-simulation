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
