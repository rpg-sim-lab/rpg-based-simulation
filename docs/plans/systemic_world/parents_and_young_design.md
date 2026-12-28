---
status: active
layer: strategy
authority: P2
audience: agent
tags: []
last_verified: "2026-12-25"
---

# Parents guard, stay near and feed their young (rpg-designer, v1, 2026-12-25)

Owner: right after wolves hold their land, before plans (#1093 8067514804, answer 3). Ticket TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG.
Read by a search agent on the PR 2 branch bb07d6b01; nothing was run. Numbers are first values in data. No run says yet how big the effect is.

## Today
- A child knows its mother and father, and births write a warm bond both ways. Nothing in behaviour reads either for care.
- No body can give another body food. The way "receive" is declared but never used.
- A child decides like an adult: it seeks food, flees and fights by itself, with an adult's body.
- The answer to an attack counts factions, not family. A newborn carries its species' newborn archetype from birth, so once grown it helps its own as a compiled body of that archetype does.
- Every kind is a child for 1440 days (one boundary in the source), so no child grows up in a run. The chosen lengths (wolf 6 days, goblin 8, human 20) come with TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES. **PR B waits for it**; otherwise care would never end.

## What the observer should see
A mother wolf rests with her pups, and they trail behind her on her rounds. If one strays in her sight, she finishes the stretch she is on and goes to it. When a spider comes at one, she goes for it, also against something she would leave alone otherwise. A village mother gives her child bread. When the young are grown, each goes its own way.

## The rule
1. **Care is a property of a kind, in data** (FAM-01: birth alone is no affection). It sits beside the birth data of the species:

| Kind | Who cares | Near (tiles) | Follow | Guard | Feeds |
|---|---|---|---|---|---|
| human, elf, dwarf, lizardfolk | both | 6 | 28 | 0.8 | yes |
| orc | both | 6 | 30 | 0.8 | yes |
| wolf | both | 5 | 34 | 1.0 | yes |
| troll | mother | 6 | one above its own round | 1.0 | yes |
| goblin | mother | 8 | 30 | 0.4 | yes |
| small plant eater | mother | 4 | 28 | 0.0 | no |
| spider | nobody | - | - | - | - |

Undead, spirits, slimes and dragonkin have no births, so no row. Written "nobody" is not the same as missing: a kind with births and no row is refused at load.

2. **Whose:** a living CHILD whose mother or father I am. Read from the two parent fields the child already has; no new list is saved. Care ends the tick the child becomes adult, or dies. "Mother" is the first parent field (births write her there). One function answers "my dependent young", one "my caring parents". (`dependent_entity_ids` has no writer; do not start to use it, name it for the clean-up.)

3. **Staying near** is one goal with two sides.
   - The young: farther than Near from every caring parent it knows the place of: it goes to the nearest one. Bid 35.
   - The parent: a young it can see is farther than Near: it goes there. The bid is the row's "follow": one above the kind's own round where it has rounds, else 28, so that a village mother does not drop her work each time. Always less than the child's, because the young should do most of the following. A test over the data checks that follow is above the round for every kind with both.
   - A parent on her round does not turn in mid-stretch: the work she holds keeps its margin. She reaches her point and goes to the young before the next one. That short delay is meant.
   - **A child walks no rounds:** the own-land bid gets a life-stage factor in data (child 0, adult 1, elder 1), as the answer to calls has one. Otherwise the same margin would keep a pup on a round of its own. An orphan walks none either until it is adult.
   - Inside Near neither bids, so both can rest, eat and work.
   - It walks to what it sees. Out of sight: to the home both share, or, for people, to the settlement they both know as theirs. No body knows by magic where the other is.

4. **Guarding** adds one term to the wish to fight in the scored brain: `guard x 40` when the target threatens my young. "Threatens" = it struck the young, or is coming for it by the one question a body asks for itself (answer 2 below), and I see the target. Nobody reads what another body has in mind. The parent needs to see or hear it; a cry of the young counts as today.
   - It is a wish, not an order. Danger, health and "can I win" still weigh. With 40 more, a middling brave mother takes on one stronger enemy that she would leave alone; a hopeless fight she still leaves.
   - It works against anyone, also a stranger of the same faction, but only while the threat lasts.
   - The plant eater's 0.0 means: it runs, and its young, staying near, runs with it.

5. **Feeding** is one new act, "give food", in reach of one tile.
   - The young: hunger at least 40, and it cannot eat what it carries. The parent: carries food the young can eat, and is itself below 85.
   - One meal per act, a typed transfer from bag to bag, nothing created. The parent keeps nothing back for itself above that line: parents eat last.
   - Needing food for the young: when a hungry young it can see has none and the parent carries none, the parent's own wish for food is read as if it were as hungry as the young, times 0.8. So it uses every way it has already: shop, field, hunt, shift. No second food goal.
   - A meat eater rarely carries food; its young eat at the carcass, because they stay near.
   - This only adds a way to eat. An orphan, or the child of empty-handed parents, does as today.

6. **A newborn has its kind's archetype facts** from the species' newborn archetype, not from its mother's. Built apart, under TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN; nothing is left to build here.

## Foundation
- Care is data beside the birth data; the other kinds use the same three effects (near, guard, feed) by a row.
- Bids are weights in data and compete on the one scale. No reflex and no fixed order.
- No new saved record. Parent fields, bond, hunger and bag exist already.
- "Give food" is a general act: from any body to any body that may take it. Only parents use it now. Gifts, alms and feeding a hurt friend are later uses, not built now.
- Later: care becomes an ambition's step ("raise a family") without a change here. Personality and the bond's warmth may scale Near and Guard later; not now.

## Order: three small PRs, each its own behaviour
A. Newborn's archetype facts: done, see rule 6.
B. Care row, staying near, guarding. After own land, the goblin/orc row and the life stages per species.
C. Giving food.

## Tests (real kernel; each with a control: same scene, kind row "nobody")
1. A pup set 12 tiles from its mother in sight: they come together, she stays within Near of it for most of a day, both still eat and sleep.
2. A foe one band stronger closes in on the young: the mother (bravery 0.5) strikes; without young she does not.
3. A hopeless foe: she leaves; the young flees too.
4. Plant eater: mother and young flee, nobody strikes.
5. Child at hunger 50, mother with two loaves: one loaf moves, one stays; the total of food changes only by the meal eaten.
6. Mother at hunger 90 with one loaf: she eats, no gift. Mother without food, child at 60: she goes to get some.
7. The tick of coming of age: no bid, no guard, no gift.
8. An orphan behaves as on main.
9. A spider hatchling: no care at all.
10. A pup 12 tiles off while its mother is in mid-round: she reaches her point, then goes to the pup, not to the next point.

## Watch in the daily runs
Young alive after one, two and three days, per kind; parents killed near their young; meals given. Expect parents to die more often in some places. The daily run is three days, so it shows the start of childhood only.

## Known limits
- A child has an adult's body: same health, strength and speed. Smaller young that grow would make care matter much more. That is a change of its own; **owner question, recommended yes, later**: "Should the young be born smaller and weaker, and grow until they are adults?"
- No adoption, no grandparents, no care by the pack.
- A parent out of sight of its young does not search beyond the shared home.

## Questions for rpg-planner, answered 2026-12-25
1. A settlement both know: compiled people have no home field; the known-places slice gives "the home settlement, else the nearest remembered settlement building that serves it". Parent and young use that one selection, and only that. Until it lands, a parent of people follows only what it sees. For wolves the shared home is the own-land home.
2. "Holds it as its target" is not read. One question already exists for the body itself ("is it coming for me", from what it sees). Guarding asks the same question about the young, plus "it struck the young". No mind is read, and there is no second rule for closing in.
3. Smaller bodies for the young have no ticket. C1 gives a body its size once, at build; growing is another thing. Filed only after the owner's answer.
