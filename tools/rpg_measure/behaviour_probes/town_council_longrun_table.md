# 8d long run: head cd5fac2f3 (run 51291042786) against base 1e60394da (run 51284656186)

3 worlds, seeds 42-49, 7,200 ticks. Cells are base / head. Shas confirmed from record file names and docs `sha`.
Every cell's death count and alive-at-end per species match its metrics doc.

## Summary

Human deaths, crowded_frontier: not clearly up. The per-seed differences average +1.9 with a spread of about 4.4 over 8 seeds (by seed 42-49: +4, +0, +0, -1, +9, -4, +0, +7).

**NEW people-on-people pair, the only one: orc/orc_clan > human/trio** (crowded_frontier, base 0 kills, head 8).

Where orcs first strike heroes (in or beside the town, or far from it): not measured. The records hold no positions for attacks or bodies.

## Alarms and hard checks

Head run's own judge against the base run (summary.json and report.md): alarm=False, compared=True; report has an Alarms section: False, a Not measured section: False. The docs files hold no alarm field, only the checks below.

| check, all 24 cells | base | head |
|---|---|---|
| hard_law | 0 | 0 |
| person_ate_person | 0 | 0 |
| person_looted_person_food | 0 | 0 |
| removed | 0 | 0 |

Equal final hashes: 0 of 24.

Records equal apart from run_id and header, cells per world: crowded_frontier 0/8, frontier_living_world 8/8, urban_political 0/8.

## testing-planner's reference facts, reproduced from base records

| fact | reader, base |
|---|---|
| goblin gone, frontier_living_world | 4 of 8 (expected 4) |
| goblin gone, crowded_frontier | 3 of 8 (expected 3) |
| small_plant_eater gone, frontier_living_world | 8 of 8 (expected 8) |
| human deaths per seed, crowded_frontier | 17.750 (expected 17.8) |
| seeds below half, crowded_frontier | 6 of 8 (expected 6) |

## crowded_frontier

### Deaths by kind and cause

| kind | cause | base | head |
|---|---|---|---|
| goblin | COMBAT | 61 | 58 |
| goblin | DEFEAT | 5 | 6 |
| goblin | STARVATION | 3 | 3 |
| human | COMBAT | 127 | 149 |
| human | DEFEAT | 8 | 5 |
| human | HAZARD | 6 | 2 |
| human | STARVATION | 1 | 1 |
| orc | COMBAT | 19 | 21 |
| orc | DEFEAT | 2 | 3 |
| orc | STARVATION | 2 | 0 |
| all | all | 234 | 248 |

### Per seed

| seed | human deaths | all deaths | townspeople left (of start) | below half | starved | births | kinds gone base | kinds gone head |
|---|---|---|---|---|---|---|---|---|
| 42 | 19 / 23 | 31 / 35 | 6 of 20 / 2 of 20 | yes / yes | 0 / 0 | 1 / 1 | none | none |
| 43 | 19 / 19 | 30 / 31 | 7 of 20 / 6 of 20 | yes / yes | 1 / 1 | 2 / 1 | none | orc |
| 44 | 22 / 22 | 34 / 36 | 2 of 20 / 2 of 20 | yes / yes | 0 / 0 | 1 / 1 | none | orc |
| 45 | 14 / 13 | 27 / 26 | 11 of 20 / 12 of 20 | no / no | 1 / 0 | 2 / 2 | goblin | goblin |
| 46 | 11 / 20 | 25 / 33 | 14 of 20 / 5 of 20 | no / yes | 2 / 2 | 3 / 3 | goblin | none |
| 47 | 18 / 14 | 28 / 25 | 7 of 20 / 13 of 20 | yes / no | 0 / 0 | 1 / 3 | goblin | goblin |
| 48 | 23 / 23 | 31 / 29 | 1 of 20 / 1 of 20 | yes / yes | 1 / 0 | 0 / 0 | none | none |
| 49 | 16 / 23 | 28 / 33 | 9 of 20 / 1 of 20 | yes / yes | 1 / 1 | 2 / 1 | none | goblin |
| mean/total | 17.8 / 19.6 | 234 / 248 |  | 6 / 6 | 6 / 4 | 12 / 12 |  |  |

Starved (seed, eid, kind, tick): base: [(43, 29, 'goblin/goblin_warband', 4322), (45, 36, 'orc/orc_clan', 4515), (46, 28, 'goblin/goblin_warband', 3873), (46, 10, 'human/town_council', 4850), (48, 37, 'orc/orc_clan', 6824), (49, 29, 'goblin/goblin_warband', 4022)]; head: [(43, 29, 'goblin/goblin_warband', 4322), (46, 28, 'goblin/goblin_warband', 3873), (46, 10, 'human/town_council', 4875), (49, 29, 'goblin/goblin_warband', 4022)]

Births by kind: base: {'human': 7, 'goblin': 5}; head: {'human': 7, 'goblin': 5}

### Hunger (human, goblin, orc)

| measure | base | head |
|---|---|---|
| samples | 19973 | 19164 |
| pressing (>=57) | 37.95% | 39.16% |
| starving (>=95) | 19.75% | 20.90% |
| meals | 855 | 815 |
| upward crossings: pressing | 557 | 528 |
| upward crossings: starving | 168 | 159 |
| upward crossings: weakened | 200 | 205 |
| eaten by way: CARRIED_FOOD | 532 | 515 |
| eaten by way: TOWN_SERVICE | 358 | 334 |

### Who kills whom

| killer > victim | people on people | base | head | head seeds |
|---|---|---|---|---|
| goblin/goblin_warband > human/bandit_company | yes | 12 | 12 | 42,44,45,46,48,49 |
| goblin/goblin_warband > human/town_council | yes | 32 | 34 | 42,44,45,46,47,48,49 |
| goblin/goblin_warband > human/trio | yes | 8 | 9 | 42,44,46,48 |
| goblin/goblin_warband > orc/orc_clan | yes | 7 | 9 | 42,43,44,45,48 |
| human/bandit_company > goblin/goblin_warband | yes | 18 | 17 | 42,43,44,45,46,47,49 |
| human/bandit_company > human/merchant_league | yes | 12 | 13 | 42,43,44,45,46,48,49 |
| human/bandit_company > human/town_council | yes | 17 | 24 | 42,43,44,45,46,47,48,49 |
| human/bandit_company > human/trio | yes | 1 | 1 | 43 |
| human/bandit_company > orc/orc_clan | yes | 1 | 1 | 46 |
| human/merchant_league > goblin/goblin_warband | yes | 3 | 2 | 44,48 |
| human/merchant_league > orc/orc_clan | yes | 1 | 1 | 44 |
| human/town_council > goblin/goblin_warband | yes | 20 | 20 | 42,43,44,45,46,47,48 |
| human/town_council > human/bandit_company | yes | 12 | 13 | 42,43,45,46,47,49 |
| human/town_council > orc/orc_clan | yes | 11 | 12 | 42,43,44,45,46,47 |
| human/trio > goblin/goblin_warband | yes | 4 | 2 | 47,49 |
| human/trio > human/bandit_company | yes | 2 | 2 | 47,48 |
| human/trio > orc/orc_clan | yes | 1 | 1 | 47 |
| orc/orc_clan > goblin/goblin_warband | yes | 21 | 23 | 42,43,44,45,46,47,48,49 |
| orc/orc_clan > human/bandit_company | yes | 6 | 5 | 42,43,44,46,49 |
| orc/orc_clan > human/town_council | yes | 33 | 33 | 42,43,44,45,47,48,49 |
| orc/orc_clan > human/trio | yes | 0 | 8 | 42,43,46,49 |

People-on-people pairs in head and not in base: ['orc/orc_clan > human/trio']

### Town people and the trio against bandits and orcs

| attacker > victim | attacks base | attacks head | first strikes base | first strikes head |
|---|---|---|---|---|
| human/bandit_company > human/merchant_league | 96 | 105 | 23 | 23 |
| human/bandit_company > human/town_council | 214 | 279 | 33 | 44 |
| human/bandit_company > human/trio | 14 | 18 | 2 | 2 |
| human/merchant_league > human/bandit_company | 63 | 90 | 10 | 12 |
| human/merchant_league > orc/orc_clan | 94 | 69 | 9 | 2 |
| human/town_council > human/bandit_company | 201 | 228 | 36 | 37 |
| human/town_council > orc/orc_clan | 351 | 315 | 44 | 35 |
| human/trio > human/bandit_company | 23 | 37 | 5 | 6 |
| human/trio > orc/orc_clan | 87 | 32 | 8 | 9 |
| orc/orc_clan > human/merchant_league | 62 | 74 | 15 | 14 |
| orc/orc_clan > human/town_council | 652 | 638 | 52 | 57 |
| orc/orc_clan > human/trio | 26 | 66 | 6 | 12 |

## frontier_living_world

### Deaths by kind and cause

| kind | cause | base | head |
|---|---|---|---|
| goblin | COMBAT | 41 | 41 |
| goblin | DEFEAT | 3 | 3 |
| goblin | HAZARD | 27 | 27 |
| human | COMBAT | 126 | 126 |
| human | DEFEAT | 8 | 8 |
| human | HAZARD | 3 | 3 |
| small_plant_eater | COMBAT | 47 | 47 |
| small_plant_eater | DEFEAT | 9 | 9 |
| small_plant_eater | HAZARD | 1 | 1 |
| spider | COMBAT | 11 | 11 |
| spider | DEFEAT | 1 | 1 |
| spider | HAZARD | 35 | 35 |
| undead | DEFEAT | 1 | 1 |
| undead | HAZARD | 9 | 9 |
| wolf | COMBAT | 14 | 14 |
| wolf | DEFEAT | 3 | 3 |
| wolf | HAZARD | 15 | 15 |
| all | all | 354 | 354 |

### Per seed

| seed | human deaths | all deaths | townspeople left (of start) | below half | starved | births | kinds gone base | kinds gone head |
|---|---|---|---|---|---|---|---|---|
| 42 | 8 / 8 | 34 / 34 | 19 of 20 / 19 of 20 | no / no | 0 / 0 | 10 / 10 | small_plant_eater | small_plant_eater |
| 43 | 11 / 11 | 43 / 43 | 14 of 20 / 14 of 20 | no / no | 0 / 0 | 14 / 14 | goblin, small_plant_eater | goblin, small_plant_eater |
| 44 | 20 / 20 | 53 / 53 | 5 of 20 / 5 of 20 | yes / yes | 0 / 0 | 13 / 13 | small_plant_eater | small_plant_eater |
| 45 | 20 / 20 | 46 / 46 | 4 of 20 / 4 of 20 | yes / yes | 0 / 0 | 17 / 17 | small_plant_eater | small_plant_eater |
| 46 | 23 / 23 | 53 / 53 | 0 of 20 / 0 of 20 | yes / yes | 0 / 0 | 9 / 9 | small_plant_eater | small_plant_eater |
| 47 | 14 / 14 | 37 / 37 | 11 of 20 / 11 of 20 | no / no | 0 / 0 | 5 / 5 | goblin, small_plant_eater | goblin, small_plant_eater |
| 48 | 20 / 20 | 47 / 47 | 5 of 20 / 5 of 20 | yes / yes | 0 / 0 | 8 / 8 | goblin, small_plant_eater | goblin, small_plant_eater |
| 49 | 21 / 21 | 41 / 41 | 4 of 20 / 4 of 20 | yes / yes | 0 / 0 | 13 / 13 | goblin, small_plant_eater | goblin, small_plant_eater |
| mean/total | 17.1 / 17.1 | 354 / 354 |  | 5 / 5 | 0 / 0 | 89 / 89 |  |  |

Starved (seed, eid, kind, tick): base: []; head: []

Births by kind: base: {'spider': 29, 'human': 9, 'small_plant_eater': 9, 'wolf': 38, 'goblin': 3, 'undead': 1}; head: {'spider': 29, 'human': 9, 'small_plant_eater': 9, 'wolf': 38, 'goblin': 3, 'undead': 1}

### Hunger (human, goblin, orc)

| measure | base | head |
|---|---|---|
| samples | 14734 | 14734 |
| pressing (>=57) | 32.41% | 32.41% |
| starving (>=95) | 12.09% | 12.09% |
| meals | 699 | 699 |
| upward crossings: pressing | 460 | 460 |
| upward crossings: starving | 109 | 109 |
| upward crossings: weakened | 148 | 148 |
| eaten by way: CARRIED_FOOD | 365 | 365 |
| eaten by way: CORPSE_FOOD | 61 | 61 |
| eaten by way: TOWN_SERVICE | 311 | 311 |

### Who kills whom

| killer > victim | people on people | base | head | head seeds |
|---|---|---|---|---|
| goblin/goblin_warband > human/bandit_company | yes | 9 | 9 | 44,46,48,49 |
| goblin/goblin_warband > human/town_council | yes | 27 | 27 | 44,46,48,49 |
| goblin/goblin_warband > small_plant_eater/wild_fauna |  | 7 | 7 | 43,44,46,48 |
| goblin/goblin_warband > spider/wild_beast_pack |  | 7 | 7 | 44,48,49 |
| goblin/goblin_warband > wolf/wild_beast_pack |  | 6 | 6 | 44,46,48,49 |
| human/bandit_company > goblin/goblin_warband | yes | 24 | 24 | 42,43,44,45,46,47,48,49 |
| human/bandit_company > human/merchant_league | yes | 25 | 25 | 42,43,44,45,46,47,48,49 |
| human/bandit_company > human/town_council | yes | 33 | 33 | 42,43,44,45,46,47,48,49 |
| human/bandit_company > small_plant_eater/wild_fauna |  | 5 | 5 | 45,47,48,49 |
| human/bandit_company > wolf/wild_beast_pack |  | 5 | 5 | 45,46,47 |
| human/merchant_league > spider/wild_beast_pack |  | 1 | 1 | 44 |
| human/town_council > goblin/goblin_warband | yes | 10 | 10 | 42,43,44,45,46,47 |
| human/town_council > human/bandit_company | yes | 21 | 21 | 42,43,44,45,46,47,49 |
| human/town_council > small_plant_eater/wild_fauna |  | 22 | 22 | 42,43,44,45,47,48,49 |
| human/town_council > spider/wild_beast_pack |  | 3 | 3 | 44,45 |
| human/town_council > undead/undead_remnants |  | 1 | 1 | 43 |
| human/town_council > wolf/wild_beast_pack |  | 4 | 4 | 42,46,49 |
| spider/wild_beast_pack > goblin/goblin_warband |  | 1 | 1 | 48 |
| spider/wild_beast_pack > human/merchant_league |  | 3 | 3 | 44,45 |
| spider/wild_beast_pack > human/town_council |  | 3 | 3 | 45,47 |
| spider/wild_beast_pack > small_plant_eater/wild_fauna |  | 11 | 11 | 42,43,45,47,48,49 |
| spider/wild_beast_pack > wolf/wild_beast_pack |  | 2 | 2 | 43 |
| undead/undead_remnants > goblin/goblin_warband |  | 1 | 1 | 43 |
| undead/undead_remnants > human/town_council |  | 1 | 1 | 43 |
| wolf/wild_beast_pack > goblin/goblin_warband |  | 8 | 8 | 42,44,46,48,49 |
| wolf/wild_beast_pack > human/town_council |  | 12 | 12 | 43,45,46,47,48,49 |
| wolf/wild_beast_pack > small_plant_eater/wild_fauna |  | 11 | 11 | 42,43,44,45,46,47,49 |
| wolf/wild_beast_pack > spider/wild_beast_pack |  | 1 | 1 | 45 |

People-on-people pairs in head and not in base: none

### Town people and the trio against bandits and orcs

| attacker > victim | attacks base | attacks head | first strikes base | first strikes head |
|---|---|---|---|---|
| human/bandit_company > human/merchant_league | 201 | 201 | 38 | 38 |
| human/bandit_company > human/town_council | 614 | 614 | 60 | 60 |
| human/merchant_league > human/bandit_company | 78 | 78 | 11 | 11 |
| human/town_council > human/bandit_company | 339 | 339 | 51 | 51 |

## urban_political

### Deaths by kind and cause

| kind | cause | base | head |
|---|---|---|---|
| human | COMBAT | 129 | 129 |
| human | DEFEAT | 14 | 14 |
| undead | COMBAT | 1 | 1 |
| all | all | 144 | 144 |

### Per seed

| seed | human deaths | all deaths | townspeople left (of start) | below half | starved | births | kinds gone base | kinds gone head |
|---|---|---|---|---|---|---|---|---|
| 42 | 10 / 10 | 10 / 10 | 22 of 26 / 22 of 26 | no / no | 0 / 0 | 2 / 2 | none | none |
| 43 | 9 / 9 | 9 / 9 | 22 of 26 / 22 of 26 | no / no | 0 / 0 | 1 / 1 | none | none |
| 44 | 28 / 28 | 28 / 28 | 0 of 26 / 0 of 26 | yes / yes | 0 / 0 | 2 / 2 | none | none |
| 45 | 27 / 27 | 27 / 27 | 0 of 26 / 0 of 26 | yes / yes | 0 / 0 | 0 / 0 | none | none |
| 46 | 28 / 28 | 29 / 29 | 0 of 26 / 0 of 26 | yes / yes | 0 / 0 | 1 / 1 | undead | undead |
| 47 | 12 / 12 | 12 / 12 | 18 of 26 / 18 of 26 | no / no | 0 / 0 | 0 / 0 | none | none |
| 48 | 12 / 12 | 12 / 12 | 18 of 26 / 18 of 26 | no / no | 0 / 0 | 0 / 0 | none | none |
| 49 | 17 / 17 | 17 / 17 | 14 of 26 / 14 of 26 | no / no | 0 / 0 | 2 / 2 | none | none |
| mean/total | 17.9 / 17.9 | 144 / 144 |  | 3 / 3 | 0 / 0 | 8 / 8 |  |  |

Starved (seed, eid, kind, tick): base: []; head: []

Births by kind: base: {'human': 7, 'undead': 1}; head: {'human': 7, 'undead': 1}

### Hunger (human, goblin, orc)

| measure | base | head |
|---|---|---|
| samples | 16462 | 16462 |
| pressing (>=57) | 34.92% | 34.92% |
| starving (>=95) | 16.18% | 16.18% |
| meals | 509 | 509 |
| upward crossings: pressing | 372 | 372 |
| upward crossings: starving | 120 | 120 |
| upward crossings: weakened | 140 | 140 |
| eaten by way: CARRIED_FOOD | 108 | 108 |
| eaten by way: TOWN_SERVICE | 437 | 437 |

### Who kills whom

| killer > victim | people on people | base | head | head seeds |
|---|---|---|---|---|
| human/bandit_company > human/merchant_league | yes | 43 | 43 | 42,43,44,45,46,47,48,49 |
| human/bandit_company > human/town_council | yes | 65 | 65 | 42,43,44,45,46,47,48,49 |
| human/bandit_company > human/trio | yes | 11 | 11 | 42,44,45,46,49 |
| human/merchant_league > human/bandit_company | yes | 1 | 1 | 49 |
| human/town_council > human/bandit_company | yes | 22 | 22 | 42,43,44,45,46,47,48,49 |
| human/town_council > undead/undead_remnants |  | 1 | 1 | 46 |
| human/trio > human/bandit_company | yes | 1 | 1 | 43 |

People-on-people pairs in head and not in base: none

### Town people and the trio against bandits and orcs

| attacker > victim | attacks base | attacks head | first strikes base | first strikes head |
|---|---|---|---|---|
| human/bandit_company > human/merchant_league | 368 | 368 | 61 | 61 |
| human/bandit_company > human/town_council | 825 | 825 | 93 | 93 |
| human/bandit_company > human/trio | 127 | 127 | 20 | 20 |
| human/merchant_league > human/bandit_company | 96 | 96 | 16 | 16 |
| human/town_council > human/bandit_company | 474 | 474 | 80 | 80 |
| human/trio > human/bandit_company | 52 | 52 | 14 | 14 |

## Heroes (the trio)

3 per seed, 24 per world and arm. frontier_living_world has no trio. Cells are base / head.

### crowded_frontier

| seed | trio deaths, all causes | heroes left alive | killed by, base | killed by, head |
|---|---|---|---|---|
| 42 | 1 / 3 | 2 / 0 | goblin_warband 1 | goblin_warband 1, orc_clan 2 |
| 43 | 1 / 3 | 2 / 0 | bandit_company 1 | bandit_company 1, orc_clan 2 |
| 44 | 3 / 3 | 0 / 0 | goblin_warband 3 | goblin_warband 3 |
| 45 | 0 / 0 | 3 / 3 | none | none |
| 46 | 0 / 3 | 3 / 0 | none | goblin_warband 2, orc_clan 1 |
| 47 | 1 / 0 | 2 / 3 | goblin_warband 1 | none |
| 48 | 3 / 3 | 0 / 0 | goblin_warband 3 | goblin_warband 3 |
| 49 | 0 / 3 | 3 / 0 | none | orc_clan 3 |
| total | 9 / 18 | 15 / 6 | bandit_company 1, goblin_warband 8 | bandit_company 1, goblin_warband 9, orc_clan 8 |

### urban_political

| seed | trio deaths, all causes | heroes left alive | killed by, base | killed by, head |
|---|---|---|---|---|
| 42 | 1 / 1 | 2 / 2 | bandit_company 1 | bandit_company 1 |
| 43 | 0 / 0 | 3 / 3 | none | none |
| 44 | 3 / 3 | 0 / 0 | bandit_company 3 | bandit_company 3 |
| 45 | 3 / 3 | 0 / 0 | bandit_company 3 | bandit_company 3 |
| 46 | 3 / 3 | 0 / 0 | bandit_company 3 | bandit_company 3 |
| 47 | 0 / 0 | 3 / 3 | none | none |
| 48 | 0 / 0 | 3 / 3 | none | none |
| 49 | 1 / 1 | 2 / 2 | bandit_company 1 | bandit_company 1 |
| total | 11 / 11 | 13 / 13 | bandit_company 11 | bandit_company 11 |

Not counted above: hero_guild bodies born later on base (world, seed, eid): crowded_frontier 43 40; crowded_frontier 46 41; crowded_frontier 47 39; urban_political 49 31. Births of that culture on head: none.

## Trio and orcs per seed, crowded_frontier

| seed | trio > orc attacks | orc > trio attacks | orc deaths | trio deaths |
|---|---|---|---|---|
| 42 | 5 / 9 | 13 / 11 | 4 / 4 | 1 / 3 |
| 43 | 56 / 9 | 4 / 12 | 4 / 5 | 1 / 3 |
| 44 | 0 / 0 | 0 / 0 | 3 / 5 | 3 / 3 |
| 45 | 11 / 2 | 1 / 11 | 3 / 3 | 0 / 0 |
| 46 | 0 / 7 | 0 / 7 | 3 / 3 | 0 / 3 |
| 47 | 0 / 3 | 1 / 8 | 1 / 2 | 1 / 0 |
| 48 | 0 / 0 | 0 / 0 | 2 / 2 | 3 / 3 |
| 49 | 15 / 2 | 7 / 17 | 3 / 0 | 0 / 3 |
| total | 87 / 32 | 26 / 66 | 23 / 24 | 9 / 18 |

Exchanges of seed 43, one row per trio-and-orc pair:

| arm | trio eid | orc eid | trio attacks | orc attacks | first tick | last tick |
|---|---|---|---|---|---|---|
| base | 31 | 34 | 23 | 1 | 2626 | 2880 |
| base | 32 | 38 | 20 | 2 | 4447 | 4755 |
| base | 32 | 35 | 2 | 0 | 4989 | 5124 |
| base | 31 | 38 | 11 | 0 | 6160 | 6410 |
| base | 31 | 35 | 0 | 1 | 6401 | 6401 |
| head | 32 | 34 | 3 | 6 | 943 | 1002 |
| head | 31 | 34 | 6 | 6 | 976 | 1068 |

Reading: seed 43 on base holds 56 of the 87 trio > orc attacks, spread over several exchanges (ticks 2626-6410) in which the orc rarely attacks back; it is not one fight. On head seed 43, trio eids 31 and 32 are killed by orc eid 34 by tick 1068, so they make no later attacks. Why the head's trio and orcs meet earlier is cause not traced (the records hold no positions or decisions).

## Last orc in seeds 43 and 44

Seed 43: head's last orc: eid 36 tick 6373 COMBAT by goblin/goblin_warband eid 30. The same eid on base: eid 36 tick 6373 COMBAT by goblin/goblin_warband eid 30.
- orc eid 35, alive at end on base; on head: eid 35 tick 4406 DEFEAT by human/town_council eid 20

Seed 44: head's last orc: eid 36 tick 6646 COMBAT by human/merchant_league eid 12. The same eid on base: eid 36 tick 6419 COMBAT by human/merchant_league eid 19.
- orc eid 35, alive at end on base; on head: eid 35 tick 6004 COMBAT by goblin/goblin_warband eid 30
- orc eid 38, alive at end on base; on head: eid 38 tick 5895 COMBAT by goblin/goblin_warband eid 30

## Record faults (footers, all 24 cells)

- base: {'unsourced_meals': 54}
- head: {'unsourced_meals': 54}

`unsourced_meals` of plant eaters is a known recorder defect.

## Not measured

- Lizardfolk: no lizardfolk body in any of the 3 worlds, so who starts lizardfolk fights is not measured.
- Diplomacy rows: not in these files.

Person flags seen in attack rows: goblin, human, orc.
