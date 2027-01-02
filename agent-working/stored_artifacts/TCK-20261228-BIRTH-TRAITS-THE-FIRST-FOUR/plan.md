---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

A body is born with none to three traits that make it special for life. The talent rank is on main; the founders' part (step 0) is on main too. What is left is one pull request in two worker runs. Revised 2027-01-02: attack and defence hold fractions now, wounds heal, and the first reader of a plan asks what is shared.

## What is shared and what is its own

- **Builds on:** the birth gift record with its one drawing rule and its one place that sets it; the progression settings as the home of the rows and their load checks; the one derivation of a body's stats (base, attributes, gear, then wounds and scars); the birth event, the body row of the review record and the potential.
- **Adds to them:** a list of trait ids on the gift, and **one step "shares" in the derivation**, between gear and wounds. A share is a pair of a stat and a part of it. The step knows no trait and no gift, so the gear properties that are planned (rarity rolls) get a call of their own: a call is one line of the design's order of bonuses, shares within a line add up, lines multiply. Until gear comes, a line with two shares on one stat is refused.
- **Takes away:** the old second way in which a trait changed a stat: `Tough` (+20 health) and `Strong` (+3 attack) written into the derivation, and `Quick` in the blow settings (`trait_graze_chances`). Nothing in the game ever gives a body one of the three. With them goes the `traits` argument of the derivation and of the graze rule. After this change a trait changes a stat in one way only.
- **Its own, and why:** the list of birth traits stands apart from the catalogue that says in words what a kind is (person, venomous, four-legged). Those words belong to the kind, are asked by what a skill requires and by who trades, have no numbers and are not handed on. Mixed, one body's gift would read as a fact about its kind.

## The change

- **A row is a trait:** a list `birth_traits` in the progression settings, apart from the catalogue that says what a kind is:

| Trait | stat | share | score | appears | handed on | kinds | draw number |
|---|---|---|---|---|---|---|---|
| strong arms | physical_attack | +0.10 | +6 | 0.03 | 0.30 | all | 10 |
| thick hide | physical_defence | +0.25 | +9 | 0.03 | 0.30 | all | 11 |
| thin skin | physical_defence | -0.25 | -9 | 0.03 | 0.30 | all | 12 |
| big frame | largest_health | +0.15 | +7 | 0.03 | 0.30 | all | 13 |

  and `most_traits: 3`. `stat` is one of three words the code knows already, the targets of the attribute table: `physical_attack`, `physical_defence`, `largest_health`. A new trait on one of them is a new row; a new stat is code, and comes only when something reads it.

- **The record:** `BirthGift` gets `traits` as its last field, a tuple of ids in the order of their draw numbers, none by default.
- **The draw,** in `birth_talent.py`: for each row open to the kind, one draw for appearing and one for each parent that has it. A row that hits is a candidate; candidates are taken in the order of their luckiest draw (draw divided by its chance, smallest first) while their stat is free and there is room. So neither the order of the rows nor thick before thin decides.
- **The draw numbers:** a trait's own number n stands in its row and is never given to another. Its three draws (appears, from the mother, from the father) use the sub ids 256 x 3n, 256 x (3n+1) and 256 x (3n+2). For n from 7 to 84 they are clear of the level-up's (at most 2,306) and the talent's (4,096 to 4,608) and stay below 65,536. So a new row changes no draw of the others.
- **The effect in one function:** `with_shares(stats, shares)` beside the attribute terms in core. `trait_shares(gift)` in `birth_talent.py` supplies the pairs of a body. It multiplies the finished sum (kind, attributes, gear). `shares` can only be handed in by name. Attack and defence keep their fractions (the one rounding against float noise stays the last step); health is rounded to the nearest whole number, half up, once, after the last line and not inside the function. Attack and health never fall below 1; defence may be 0 and stays 0. Called
  - in the derivation after gear and before wounds and scars, through the argument `shares` that takes the place of `traits`;
  - in `with_birth_gift`, on the final values of a new body; a body with a share on health is then at full health, any other keeps the health it has. The stored base stays the kind's own, so nothing is counted twice.
- The shares of one stat never add up: at most one trait a stat. This is line 3 of the design's order of bonuses; say so at the function. The list of lines as data comes with the first gear property, not now (rpg-designer's choice in the first version of this plan).
- **The potential** adds each trait's score.
- **What a watcher sees:** the birth event and the body row name the traits; the page shows them beside the talent.

**Refused at load:** two traits of one id; an unknown stat or kind; a share of -1 or less; a chance outside 0 to 1; a draw number that is missing, repeated or outside 7 to 84.

**Refused at restore:** a saved trait whose row is gone, as with a rank.

**Every kind** may have each of the four: all of them have attack, defence and health.

## Steps

Run (a), the record:
1. The seeds and the pair rule of the finish line, committed before any code.
2. The rows, the refusals, the field with its checkpoint rule (none for older files; it covers the body's gift and the father's on a pregnancy), the draw, the births, the survivors.

Run (b), the effect:
3. The old way out: `Tough`, `Strong`, `Quick`, `trait_graze_chances` and the `traits` arguments. Callers: the apply, the survivor rebuild, the reach of an older checkpoint (`checkpoint_fields`, `_own_reach`), the builder's graze rule; tests that hand it in by position; the lines of the attribute contract, chapter 01 and chapter 02. Old saves, survivors and a campaign's `trait_distribution` may still hold the words: they stay there and do nothing. Nothing in a shipped world moves.
4. The twin scene, red; the shares in the two places.
5. Event, row, page, potential.
6. The finish line, written down in the pull request.
7. Docs: chapter 01 (stats: the share; "Birth talent": the traits), the attribute contract, the review record's row; the mechanism `genetics_aptitude` in the registry names the traits too; the entry of the divergences; `docs/core` only where a line becomes wrong.

## The finish line

Five pairs of brothers, of two kinds or more, born in the kernel, then grown to level 10 at once by the normal level-up. The seeds and the rule that picks the pairs (for each seed, the first litter of two, its two children) are committed before the code, so nobody can choose them by the result. A pair is apart when full health or the strength of the blow differs by 10% of the smaller. At least three of five. Then the pair that differs most fights the same enemy, each alone, and the record tells how they *behaved*: skills used, steps back, running, grazes if they exist by then, whom they choose when there are two, when they leave.

- **Beside it, the same five pairs with every extra point at 0 and every trait's share at 0:** what is apart there comes from where the points were placed, the rest from birth.
- **Fifty pairs by the same rule,** reported as a share. The five are the finish line, the fifty say how far to trust them.
- **Fewer than three of five: stop.** No merge, no other seeds, no tuned numbers. The owner is told, with the table.
- **Say what the scene leaves out:** raised at once, the brothers have had no fights and no wounds, which weigh in the placing too. In a world brothers have more to differ by.

## Not in this change

More traits; night sight, quick hands and other stats; traits a body believes to see in another; gear properties that hand in shares.

## Hazards

- `recalculate_combat_stats` is called in many test files: the new argument is optional and empty by default; a call that hands in `traits` is one of the old way.
- The checkpoint digest gets a new version, since the gift holds one field more: the next free number when the pull request joins main (the eating delivery takes one as well).
- The sub ids: the level-up choice uses at most 2,306 (it indexes the nine attribute names), the talent 4,096 to 4,608, the traits 5,376 to 65,024 (computed for n from 7 to 84; 5 and 6 would hit the talent's). A test computes it over all nine names.
- The apply phase is a hot path: a body without traits returns at once.
- `get_effective_stats` runs after a level-up, gear, a wound: the share must not grow with each run. A row in the tests repeats it.
- Threat judging reads attack, defence and health of the real body, so a strong brother also looks stronger. That is right.
- **Survivors:** `with_birth_gift` sets the gift and multiplies; the recalculation after it overwrites the result from the stored base. So the share must be handed to that recalculation too, and then acts once.
- **Filling older checkpoints:** a filled `traits` must also clear the kept canonical form of the gift's lifecycle and of the body, as the reach does for its records, or the digest differs from a fresh one. The rule for the field comes after both rules that turn an older gift into this one.
- **The guard on the readers of the gift** counts function names: `trait_shares` joins its list, and the apply becomes a named reader.
- `base_atk` and its like are read elsewhere as "the kind's own": do not touch them.

## What moves

Every hash of a world with a carrier; about one body in ten carries something at the start, about one in four after many generations. Listed, not tuned.

**Disclosed:**
- The big frame also raises the lasting health a body has earned by surviving near death, since that is part of the finished sum.
- Health is a whole number, so a big frame on a very small body (fewer than 4 health) shows nothing.

## Shared mechanism

A share on a stat, in one function and at one line of the order of bonuses. Planned second user: gear properties. Design-fit review before code and on the finished change.

## Revert

The pull request alone. A checkpoint written after it is then refused, as with every removed field.
