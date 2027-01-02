---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

A body is born with none to three traits that make it special for life. After `TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND`. The last part of the milestone: its scene is the finish line. Two pull requests: the founders' traits first, since that is a mend of its own and can be judged alone. The second takes two worker runs.

## First pull request: founders get the traits of their archetype

- `with_declared_content` gives the founder the traits of its population's profile, as a spawned body has them. No profile, no traits.
- Fireball gets its second line, `{trait: "magic_sensitive"}` (one data row). Elves, spirits, dragonkin and the mages, healers, druids and shamans whose archetype has the trait learn it; other humans and goblins no longer do.
- What a body has learned it keeps.

## Second pull request: the birth traits

- **A row is a trait:** a list `birth_traits` in the progression settings, apart from the catalogue that says what a kind is:

| Trait | stat | share | score | appears | handed on | kinds | draw number |
|---|---|---|---|---|---|---|---|
| strong arms | attack | +0.10 | +6 | 0.03 | 0.30 | all | 10 |
| thick hide | defence | +0.25 | +9 | 0.03 | 0.30 | all | 11 |
| thin skin | defence | -0.25 | -9 | 0.03 | 0.30 | all | 12 |
| big frame | health | +0.15 | +7 | 0.03 | 0.30 | all | 13 |

  and `most_traits: 3`. `stat` is one of three words the code knows: attack, defence, health. A new trait on one of them is a new row; a new stat is code, and comes only when something reads it.

- **The record:** `BirthGift` gets `traits`, a tuple of ids, none by default.
- **The draw,** in `birth_talent.py`: for each row open to the kind, one draw for appearing and one for each parent that has it. A row that hits is a candidate; candidates are taken in the order of their luckiest draw (draw divided by its chance, smallest first) while their stat is free and there is room. So neither the order of the rows nor thick before thin decides.
- **The draw numbers:** a trait's own number n stands in its row and is never given to another. Its three draws (appears, from the mother, from the father) use the sub ids 256 x 3n, 256 x (3n+1) and 256 x (3n+2). For n from 7 to 84 they are clear of the level-up's (up to 2,305) and the talent's (4,096 to 4,864) and stay below 65,536. So a new row changes no draw of the others.
- **The effect in one function:** `with_shares(stats, shares)`, where `shares` are pairs of a stat and a share. It knows no trait and no gift, so gear or a wound can hand it pairs later. `trait_shares(gift)` in `birth_talent.py` supplies the pairs of a body. It multiplies the finished sum (kind, attributes, gear) and rounds to the nearest whole number, half up. Attack and health never fall below 1; defence may be 0 and stays 0. Called
  - at the end of `recalculate_combat_stats`, before wounds and scars, through a new optional argument `shares` (`traits` there already means the identity's traits);
  - in `with_birth_gift`, on the final values of a new body, whose health is then full. The stored base stays the kind's own, so nothing is counted twice.
- The shares of one stat never add up: at most one trait a stat. This is line 3 of the design's order of bonuses; say so at the function. The list of lines as data comes with the first gear property, not now.
- **The potential** adds each trait's score.
- **What a watcher sees:** the birth event and the body row name the traits; the page shows them beside the talent.

**Refused at load:** two traits of one id; an unknown stat or kind; a share of -1 or less; a chance outside 0 to 1; a draw number that is missing, repeated or outside 7 to 84.

**Refused at restore:** a saved trait whose row is gone, as with a rank.

**Every kind** may have each of the four: all of them have attack, defence and health.

## Steps of the second pull request

Run (a), the record:
1. The seeds and the pair rule of the finish line, committed before any code.
2. The rows, the refusals, the field with its checkpoint rule (none for older files; it covers the body's gift and the father's on a pregnancy), the draw, the births, the survivors.

Run (b), the effect:
3. The twin scene, red; the shares in the two places.
4. Event, row, page, potential.
5. The finish line, written down in the pull request.
6. Docs: chapter 01 (stats: the share; "Birth talent": the traits), the core attributes doc, the review record's row.

## The finish line

Five pairs of brothers, of two kinds or more, born in the kernel, then grown to level 10 at once by the normal level-up. The seeds and the rule that picks the pairs (for each seed, the first litter of two, its two children) are committed before the code, so nobody can choose them by the result. A pair is apart when full health or the strength of the blow differs by 10% of the smaller. At least three of five. Then the pair that differs most fights the same enemy, each alone, and the record tells how they *behaved*: skills used, steps back, running, grazes if they exist by then, whom they choose when there are two, when they leave.

- **Beside it, the same five pairs with every extra point at 0 and every trait's share at 0:** what is apart there comes from where the points were placed, the rest from birth.
- **Fifty pairs by the same rule,** reported as a share. The five are the finish line, the fifty say how far to trust them.
- **Fewer than three of five: stop.** No merge, no other seeds, no tuned numbers. The owner is told, with the table.
- **Say what the scene leaves out:** raised at once, the brothers have had no fights and no wounds, which weigh in the placing too. In a world brothers have more to differ by.

## Not in this change

More traits; night sight, quick hands and other stats; traits a body believes to see in another; the old `Tough`, `Quick`, `Strong`.

## Hazards

- `recalculate_combat_stats` is called in 11 test files: the new argument is optional and empty by default.
- The apply phase is a hot path: a body without traits returns at once.
- `get_effective_stats` runs after a level-up, gear, a wound: the share must not grow with each run. A row in the tests repeats it.
- Threat judging reads attack, defence and health of the real body, so a strong brother also looks stronger. That is right.
- **Survivors:** the gift is set on the body before its stats are worked out anew, and the share acts there once; not again in `with_birth_gift`, which leaves a body with a gift alone.
- `base_atk` and its like are read elsewhere as "the kind's own": do not touch them.

## What moves

First pull request:
- Every hash of a compiled world with founders.
- Who learns Fireball: ordinary human heroes and goblins lose it, however clever they are. Elves, spirits, dragonkin and the mages, healers, druids and shamans keep it.
- Campaign survivors carry the traits of their archetype from now on. Bodies of a camp still have none.
- A mage's child does not have `magic_sensitive` unless its kind has it: the trait belongs to the archetype, not to the blood.

Second: every hash of a world with a carrier; about one body in ten carries something at the start, about one in four after many generations. A thin-skinned or thick-hided body of small defence shows no difference until it has grown. Listed, not tuned.

**Disclosed:**
- The big frame also raises the lasting health a body has earned by surviving near death, since that is part of the finished sum.
- The design rounds once, at the very end of a blow. Attack, defence and health are stored as whole numbers, so the share is rounded there and the blow again later. The difference is at most half a point of the stat.

## Shared mechanism

A share on a stat, in one function. Users to come: gear properties, wounds, hunger, each on its own line. Design-fit review before code.

## Revert

Each pull request alone. A checkpoint written after the second is then refused, as with every removed field.
