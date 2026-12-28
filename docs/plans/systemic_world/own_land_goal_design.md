---
status: active
layer: strategy
authority: P2
audience: agent
tags: []
last_verified: "2026-12-25"
---

# Own land: a goal for bodies that keep a territory (rpg-designer, v1, 2026-12-25)

> Written by rpg-designer (draft sha256 725002170fa6bb122b7468e6122e866ca0b4b1ead90b58a7d265cafca1611d29), landed by rpg-planner on 2026-12-25 for TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND.

Slice 4 of the approved order (#1093 8062534127). It does not wait for "go to a known place".
Read on the PR 2 branch a3b7133ed, partly by a search agent; hand sums. Nothing was run. Numbers are first values in data.

## Today
- A fed, rested, safe wolf **stands still**: no goal, no idle walk.
- It keeps a home tile (its birth or placement tile), but nothing brings it back and nothing ever changes it. The size word in the species data (small, medium, large) is read only as "has a home".
- Wolves are placed in their den region; the plant eaters start mostly in the forest next to it. So the first lands may well feed badly.
- The old leash can hold a body to an area, but it is off everywhere, and switched on it would pull a wolf home before it eats or fights. **Not used here.** Own land is a wish, not a chain.

## What the observer should see
Wolves live in an area. They walk their rounds a few times a day and lie down between them. After a hunt far away they come home. When their land stops feeding them, they settle where they last ate.

## The rule
1. **Own land** = the home tile plus a radius from the size word: small 8, medium 15, large 25 tiles.
2. **Who has the wish:** a body with a home whose drive profile has a territory drive. That is data: wolf, spider, troll and slime today. No kind is named in code. Without the drive, no goal.
3. **The rounds.** Eight fixed points around the home, at two thirds of the radius. Each point is the aim for 300 ticks (about eight a day), and the next follows. The point depends only on the tick, the body's id and its home, so nothing is stored and nothing is drawn. A point the body has given up on, or that cannot be stood on, is skipped.
4. **When the goal bids:** the body is off its land, or it has not yet reached the current point. Once there, the goal ends and is silent until the next point. So the wolf rests in between.
5. **The bid:** 20 + 15 x territory drive; for a wolf (0.9) about 33. Above the floor of 20, below danger and pressing needs. Two named weights in data.
6. **It walks** with the ordinary walk to a tile; its own home and the points around it are places it knows.

## Leaving
- **One new saved fact beside the home:** the tick when the land last fed the body. It starts at the tick the home was given, and every meal eaten on the land renews it.
- **When a body eats OFF its land, and its land has not fed it for 2 days, the place of that meal becomes its new home.** The meal is the only event that moves a home; there is no moment without a home and no check each tick.
- Why 2 days: a wolf gets hungry enough to hunt after about half a day and starves after about a day and a half. Two days are three or four missed meals.
- Never inside a settlement (the test for settlement regions exists); then the next meal counts.
- Only for bodies that have the wish. Other homes stay as they are.

This is lawful for a young body too: it inherits its mother's home, and moves when that home does not feed it.

## How it fits the later slices
- **Slice 5:** "hold my land" is the wolf's default aim: a plan of some days made of these rounds. The same fact, "has not fed me for 2 days", is one of its failure reasons. The higher of the two bids counts, never the sum.
- **Slice 7:** the drawn answers decide whether the wolf stays or goes. "Find new land" then ends with the same change of home. The automatic move above gives way to the drawn answer for bodies that hold this aim.
- One function answers "is this on my land?" and one answers "does my land feed me?". Everything asks these two.

## Not in it
- **Driving off trespassers.** Nothing notices them today. A wolf still fights by the usual reasons (prey, danger, a wounded pack mate). The smallest later step is one more weight in the wish to fight, "on my own land". It needs its own reading, because it makes the wild land near towns more deadly. I ask the owner then.
- One land for a pack. Each wolf has its own, and they overlap in the den. Two wolves leave each other alone today.
- Water and dens: animals do not use them.
- Removing the leash code: its own clean-up, later.

## Tests (real kernel)
1. A fed wolf walks to at least four different points in a day and stays on its land; control: territory drive none, it stands still.
2. A wolf put 30 tiles away, fed and safe, comes home.
3. A hungry wolf hunts off its land and is not pulled back before it has eaten.
4. A land without food: after 2 days the first meal elsewhere moves the home, and the rounds go around the new one. Control: a meal elsewhere after 1 day changes nothing.
5. A meal inside a settlement never moves a home.
6. **Second species, spider, in the real kernel,** with its small land, by data only.
7. A body with a home and no territory drive that keeps none (the small plant eater) behaves as before.
8. Danger during the rounds: it flees or fights as today.

## The follow-up for goblins and orcs
A separate small PR right after this one. Goblins and orcs have a home, but their drive profile (`opportunistic_raider`) has no territory drive, so without this they stand still when they need nothing. The profile gets territory "medium" (0.6): the bid is 20 + 15 x 0.6 = 29, below hunger, danger and gathering near by, and they walk rounds around their camp.
- The same drive already breaks ties when a body picks a target in a fight. The PR says so and has one test row for it.
- Real-kernel row: a goblin with no need walks to at least four points in a day; control on main: it stands still.
- The orc warchief walks rounds like his band, in the same PR. His profile is `disciplined_protector`, which guards, elves, dwarves and heroes share, so that row gets no territory drive (the target-choice tie-break would read it for all of them). He gets a profile row of his own, `warband_leader`: the same drives plus territory "medium". Check first that nothing reads the profile by its id. Row: the warchief walks his rounds; a town guard's target choice is unchanged. (rpg-designer, 2026-12-25)
- Once camps have a territory drive, they also move home to their last meal by the same rule; the PR body says so.
- Undead have neither the home nor the drive; spirits and dragonkin have a small home and no drive. They wait for ambitions.
- `opportunistic_raider` is shared with two human archetypes (bandit_scout, bandit_cutpurse). They have no home, so they get no rounds. The target-choice tie-break reads the profile id, which only born and spawned bodies carry today: the PR body says whose choice moves, humans included.

## Intruders (owner, #1093 8067514804, answer 1)
TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS. Built as its **own PR**: it starts new fights, so it must be read alone. Order: own land, goblin/orc row, parents and young, then this.

**One question, "is this body intruding on my ground?", answered in one place.** Goal scoring, tactics and the attack law all read that answer. It is yes only when all four hold:
1. The observer's own data calls the other's group intruders (`contextual_intruder_groups`). That row exists today for the wild beast pack (town, heroes, goblins, bandits, orcs) and the swamp tribe (heroes, town, merchants). A kind without the row has no intruders.
2. The other stands on the observer's ground. **First version: own land only** (home plus radius, the same function as in the own-land goal), for any body that has it, also a troll or a spider. The people's half, "a region its faction holds", comes later: a region stores its owner as one of four legacy groups today, so the tribe's swamp and a town conquered by orcs look the same. It comes with or after TCK-20261225-A-REGION-STORES-ITS-REAL-FACTION-AS-ITS-OWNER, inside the same one function. The first version writes no branch and no hand-made test for it.
   **Known limit until then:** the swamp tribe's intruder row has no effect.
3. The observer sees it now. A report or a memory is not enough.
4. The other is not a member of its own side.

**What follows:** the intruder counts as an enemy, nothing more. The brain still weighs danger, "can I win" and what it was doing; a weak or timid body lets the stranger pass or leaves. No chance, no forced attack.
**It ends** when the stranger leaves the ground, or is out of sight. A chase that rests only on trespass stops there. If blows have fallen, the ordinary fight rules go on.
**A known person is not excused in the first version.** Traders and guests are a later wish.

**Expected, to disclose:** people who gather in the den or the forest beside it can be attacked by a wolf that believes it can win. So more deaths of gatherers and wolves are likely; I cannot say how many.

**Tests, real kernel:** a townsperson on a wolf's land, seen: treated as an enemy; the same one a tile outside: not; unseen: not; a second kind with own land (a spider) by its row; a goblin on the wolf's land; the wolf breaks off when the goblin leaves unhurt; a kind with no row does nothing; a weak wolf before a strong hero does not attack.

## Help for their own: `defend_weight` per archetype (owner, answer 2)
TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK. The merge ask lists these values.

Townspeople keep their values: guard 1.0, hero 0.8, blacksmith 0.3, worker, merchant and healer 0.1.

| Archetype | Value | Why |
|---|---|---|
| goblin_scout, bandit_scout | 0.3 | watch and run |
| bandit_cutpurse | 0.4 | loyal while it pays |
| goblin_raider, goblin_archer, lizardfolk_scout | 0.6 | fight as a band |
| orc_brute, dwarven_hunter, dragon_cult_champion | 0.7 | fighters of close clans |
| goblin_warlord, forest_ranger | 0.8 | leads or protects |
| orc_warchief | 0.9 | as near to a guard as raiders have |
| forest_druid, spirit_guardian | 0.6 | guards a place and its people |
| undead_sentinel, lizardfolk_shaman, moon_cult_sorcerer | 0.5 | bound to its post or rite |
| arcane_mage | 0.4 | helps from behind |
| apprentice_mage | 0.3 | willing, weak |
| hungry_wolf | 0.5 | pack animal |
| alpha_wolf | 0.8 | leads the pack |
| cave_spider, swamp_troll, wild_small_plant_eater | 0.0 | lives alone, or only flees |

0.0 is written down, not left out: a missing value is refused at load. An animal's own side is its own kind, as already told to the owner, not every wild animal.
**Reading the size** (from the source, for a typical rested body, its own faction, a foe it can beat): 0.1 never answers; 0.3 answers up to about 13 tiles; 0.4 and more answers as far as the body hears (spider 8 tiles, most kinds 16, goblin 18, wolf 19). Against a foe it judges unbeatable: 0.3 and 0.4 never, 0.5 up to 8 tiles, 0.6 up to 13, 0.7 up to 17, 0.8 and more always. These reaches hold for bravery 0.5 (the bid is multiplied by 1 + 0.5 x bravery). Compiled goblins, bandits and wolves are braver, so they answer from farther: a goblin scout with 0.3 from about 18 tiles, not 13. The merge ask lists the reach at each kind's typical bravery. rpg-designer keeps the table with these reaches.
Own PR after the scored brain, not in the same daily run as the intruders.

## Watch in the daily runs
Share of time wolves are on their own land; homes moved per day; wolf deaths by hunger before and after. Walking costs no hunger today, and little stamina: 3 a step against 2 regained every tick, so a 20-tile round costs about 20 and is back after about 10 ticks of standing. But the rounds bring wolves near more bodies: **more fights are expected**, and I cannot say how many.

## Rulings by rpg-planner (2026-12-25)
1. The size word becomes a radius through its own table in data (small 8, medium 15, large 25), read by the one function that answers "is this on my land?". The word itself and the rule "keeps a home" do not change. The old leash has a default in the same source file; it is not a reader of this table.
2. Three kinds of meal set the last-meal tick (carried food, a carcass, a bought meal), so the land fact is not written by any of them. It is written once, where an accepted meal takes effect, so that a refused meal moves nothing. The implementer names that place in the plan, and the plan gets a design-fit reading because the tick and the moving home are saved state.
3. The slice lands after the town fallback (#1365), the removal of the region goal (#1352) and the scored brain. The nearest known-place errands and flight still take a wolf away; that is intended.
4. A home that moves emits a typed event with the old place, the new place and the reason, so that the daily run can count it.
