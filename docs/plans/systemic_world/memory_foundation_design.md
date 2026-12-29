---
status: active
layer: strategy
authority: P2
audience: agent
tags: []
last_verified: "2026-12-28"
---

# Memory: what a creature keeps, and what it lets go (rpg-designer, v2, 2026-12-28)

**In plain words.** A creature remembers the last minutes exactly, a few great moments of its life for good, and for the rest it keeps opinions: whom it trusts, which kind is dangerous, where food was. Opinions grow vague with time. An old spring becomes "somewhere in the north", an old quarrel cools, and a wolf met long ago becomes "a wolf like any other". Nothing is worked out while nothing happens, so memory stays cheap however long a life is.

**Approved by the owner on 2026-12-28 (#1093 8138663775):** "yes, but don't add little cases that cost effort but no clear value in simulation". v2 is v1 (1b701418) with the little cases taken out.

*Basis:* the owner on 2026-12-28 (#1093 8138312035): "a good foundation model, both for operations and optimizations: short-term memory and long-term memory, or fuzzy one ... if we poorly design this, we will suffer from performance issues ... should support other features, but don't just design this to feed others". INSPECTED on main 058eb8ffa (list: `rpg-designer-memory-inventory-2026-12-28.md`); nothing was run or measured. All numbers are first values in data.

## Today
Over thirty separate records, built one by one, each for one use.
- **The same fact many times.** One blow is written into a grudge, a feeling and a fight record, and may also reach a strength estimate and a danger report. Eight records can say "this one is dangerous".
- **Nothing cools.** Within a run, trust, grudge and feelings never fade.
- **No limit where it matters most.** The five records of ties to other creatures (trust, grudge, feelings, defeats and so on) have none, and every change copies them all; only the strength estimates are limited, to 8. This is the real performance risk of a long, crowded world.
- **Work for nothing.** With an enemy near, a body rewrites what it thinks of him again and again even if nothing changed.
- **More than ten records are empty shells**, never written or never read.
- **Trust has two scales.** It is stored from -1 to 1 with 0 as the start, but most readers take a missing one as 0.5. So a first small kindness would make a body less trusted than a stranger (ticket TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER).
- **Good pieces to keep:** known places (limited, told or seen), danger reports (short), rumours that grow less certain, the danger a kind taught me, the story of great moments.

## The model: three stores
| Store | Holds | How long | Size |
|---|---|---|---|
| **Now** (short-term) | the running fight, who hit me last, warnings just heard, ground just searched | minutes to a day, exact | 4 to 8 each; ground just searched 128 small marks |
| **Great moments** (long-term) | near death, a great victory, someone lost, betrayal: what, who, where, when | for life; the least important goes when full | 20 |
| **Opinions** (long-term, fuzzy) | one card per subject: a creature, a kind, a place, later a path | fades; the weakest is forgotten when the store is full | below |

**How they work together.** Something happens -> it is in *Now* -> it changes the opinion about whoever and wherever it concerns, at once -> the event itself is dropped. Only a big one is also kept as a great moment. So a creature does not keep a hundred blows; it keeps "I hate him, and he is stronger than me", and the one night it nearly died.

**How big is a moment?** How badly it hurt or how much it gained, and how surprising it was. The rule exists for fights today; it becomes the one rule.

### The card
Every card has the same four things: **subject; what I think; how sure and from whom (saw, was told by); when last renewed.** What I think differs by sort of subject:

| Subject | What I think | Replaces |
|---|---|---|
| **A creature** | trust; grudge; how well I know it; how strong it seemed; how often it beat me; what it is to me (kin, friend, rival, sworn enemy) | the eight records above |
| **A kind** | how dangerous; how many fights I had with it (v6) | keeps today's record |
| **A place** | what it is, where, how it was when last seen, refused me, who told me | keeps today's record |
| **A path** | known paths of the character design, part 3c | planned; comes in as one more sort |

Trust ("does it keep its word") and grudge ("it hurt me") stay two numbers: one can fear and respect the same creature.
**A new sort of subject later** (a region, a group, an item) is a row with its limit and its fading, plus the few facts it holds. That is the room to grow. Nothing is built for a use nobody has yet.

## Fuzzy: how opinions fade
Fading is **calculated when the card is read**, from the day it was last renewed. Meeting, seeing or hearing of the subject renews it.

**One rule for creatures:** trust, grudge and the strength I saw are half as strong after **20 days** (the same time as for known paths) and drift towards what I would think of a stranger of that kind. **One exception:** a card tied to a great moment (he killed my brother, she saved my life) or to family never falls below half.

**One rule for places:** exact for **10 days** after it was last seen, then only the region is left. From there on it is the same as a rumour, and the search that exists for rumours finds it again. There are no steps in between and no date for forgetting. Places used daily are renewed daily, so nobody forgets its home.

Kinds do not fade: only new fights change what I think of a kind.

## Limits
Sixteen creatures, eight places of each sort (as today), paths as in the character design; the same for every kind, except the paths. When a store is full, the weakest *after fading* goes first. That one number is enough: family and blood feuds stay because they never fall below half. A villager in a big town therefore knows sixteen people well and the rest only as "one of us" or "a goblin", which is what the faction and the kind already say.

## Seven laws, so that it stays fast
1. **Nothing happened, nothing written.** Seeing the same thing unchanged is no event. A renewal is written at most every 50 ticks, as for places today.
2. **Fading is arithmetic at reading.** No sweep over all creatures, no nightly cleaning.
3. **Every store has a limit in data.** A test refuses a memory record without a limit, without a writer or without a decision that reads it.
4. **One door in, one door out, per store.** Features ask "what do I think of X?" and get one answer, already faded. They never walk through the store or keep a copy.
5. **A write copies one small store**, never all of them. With a limit of 16 the price is the same on day 1 and on day 100.
6. **An opinion holds no list of events.** It may point to one great moment.
7. **A calm look never makes a frightening memory smaller.** Today it can: seeing an old enemy again without a fight resets how much he matters, so he is forgotten first (seen in a run: importance 0.51 fell to 0.14).

**The bound on paper:** a medium creature keeps at most 16 creatures, about 14 kinds, 8 places of each sort, 6 paths, 20 moments and a handful of "now". That is a few hundred small entries however long it lives. Today there is no such number.
**The check:** the size of all memories and the time spent on them, before and after steps 2a, 2b and 3, with the existing performance tool, at 500 creatures. A step that makes a tick slower does not go in without a reason.

## What you will see
- Two neighbours quarrel over a blow and are fine again after some weeks; the killer of a brother is hated for life.
- A hunter remembers "deer, somewhere past the river", goes there and searches.
- A guard who beat a weak orc long ago is surprised when that orc comes back strong.
- The life story shows the moments that mattered, not the last twenty.

## Order: each is one PR
| # | Step | You see |
|---|---|---|
| 1 | The empty shells go, in the one approved cleaning change that may move the state fingerprint; the new ones are listed below | nothing |
| 2a | **One card per creature.** Trust is first read on one scale; then trust, grudge, feelings, defeats and sworn enemies become one card, with the same numbers read by the same decisions; limit 16 | nearly nothing: far strangers are forgotten in big worlds |
| 2b | The strength estimate moves into the card; written only on a change | a dangerous enemy seen in peace is not forgotten |
| 3 | Opinions of creatures fade; great moments and family hold them | quarrels cool, blood feuds stay |
| 4 | Great moments: the least important goes, not the oldest | better life stories |
| 5 | Places grow vague: after 10 days only the region is left | searching for a half-remembered spring |
| 6 | Known paths (3c) as a further sort | the character design |

**Shells removed in step 1 (done, TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR).** Already approved on 2026-12-24 (#1093 8026826158): the event list, safe and dangerous routes, resource sites, visited regions, failed searches, home base, the private trust and partner records, the causes of defeats. **Approved with this page:** per-person debt, fear and importance; betrayal lists; fondness for places; stored guesses and their search zones. None has both a writer and a decision that reads it. "How well I know it" and "sworn enemy" have readers but no writer; they are not removed but become part of the card.

**Trust on one scale:** -1 to 1; a stranger is 0, "no opinion". A decision that works from 0 to 1 converts in one place (0 becomes 0.5), so strangers are treated as in most decisions today.

Step 2 is the large one: two PRs. Steps 1 and 2 are the foundation: **known paths and the beliefs-and-telling part of the cognition design (C4) wait for them.** 4 goes together with part 8a of the character design. The count of fights per kind (M6) does not wait.

**What changes in the cognition design:** its planned record of beliefs about bodies (`BodyBelief`, limit 12, separate from trust and grudge) *becomes this card*, so there is one record per creature, not two. Everything else there stays: what is told, one grade less sure each time it is passed on, no lies.

## Not now
- Memories that are wrong in themselves, dreams, sorting memories at night: fading and wrong guesses already give errors.
- A shared memory of a group or town. Telling passes opinions on, one creature to another.
- Opinions about regions; different memory sizes by wits; more steps between exact and vague.
- Forgetting skills and paths: the character design has its own rules.
