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

Slice 4 of the approved order (#1093 8062534127), third PR, after "go to a known place".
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
6. **It walks** with "go to a known place"; its own home is a place it knows.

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
- Undead, spirits and dragonkin have neither the home nor the drive and wait for ambitions.

## Watch in the daily runs
Share of time wolves are on their own land; homes moved per day; wolf deaths by hunger before and after. Walking costs no hunger today, and little stamina: 3 a step against 2 regained every tick, so a 20-tile round costs about 20 and is back after about 10 ticks of standing. But the rounds bring wolves near more bodies: **more fights are expected**, and I cannot say how many.

## Rulings by rpg-planner (2026-12-25)
1. The size word becomes a radius through its own table in data (small 8, medium 15, large 25), read by the one function that answers "is this on my land?". The word itself and the rule "keeps a home" do not change. The old leash has a default in the same source file; it is not a reader of this table.
2. Three kinds of meal set the last-meal tick (carried food, a carcass, a bought meal), so the land fact is not written by any of them. It is written once, where an accepted meal takes effect, so that a refused meal moves nothing. The implementer names that place in the plan, and the plan gets a design-fit reading because the tick and the moving home are saved state.
3. The slice lands after the town fallback (#1365), the removal of the region goal (#1352) and "go to a known place". The nearest known-place errands and flight still take a wolf away; that is intended.
4. A home that moves emits a typed event with the old place, the new place and the reason, so that the daily run can count it.
