---
status: active
layer: strategy
authority: P1
audience: agent
tags: []
---

# A creature leaves a place that cannot help it and goes to another one

Design v1, rpg-designer-ubuntu, 2027-01-01, read on main 286331061. Confirmed by rpg-designer on 2027-01-01 with rule 8 added. Asked for under rpg-private#2 8276534474; milestone 1, changes 1 and 2 of the one plan. Home after the read: `docs/plans/systemic_world/`, in the batch's PR. "(seen)" = in a record of the daily run 52855949012; "(read)" = in the source; "(inferred)" = neither.

## The fault

At a shop, the arrival asks "would a sale happen?" without asking whether the shop serves this body. The service asks it, and answers with nothing. The sale counts as a success, so the body asks again for ever (read). The door does write the refusal, but only a new choice reads it, and the visit never ends, so no new choice comes (read).

## Rules

1. **One question, one answer.** One function answers "what does this place do for this body now, for this service?". The arrival, the service itself and the memory all use that answer. Today they ask three different questions.
2. **Every visit ends with one reason from this list:**

| Reason | When | The goal ends as | Remembered on the place |
|---|---|---|---|
| served | the body got it, or needs nothing more here | completed, as today | no; an older refusal for that service is cleared |
| refused | the place does not serve this body | abandoned, `REFUSED` | yes |
| cannot now | the shop has no coin for even one unit, no room or no stock; no shift to give or no wage for it; not working | abandoned, `WAY_CLOSED` | yes |
| full | no free bed | abandoned, `WAY_CLOSED` | yes |

3. **What is the body's own matter is never held against the place:** nothing to sell, not hungry, too little coin for a meal or bed (one price everywhere). The visit ends; nothing is remembered. So a full inn is remembered, an inn the body could not pay is not.
4. **A place is asked for everything the goal can use before the visit ends.** For hunger, in today's order: sell, eat, work. Each service that said no is remembered by itself. If one said yes, the visit was served.
5. **A present threat does not end a visit** (as today): the body deals with the threat first.
6. **A refusal bars one service at one place** for `place_recheck_ticks` (600, in data), then the place may be tried again. Never another service there, never another place. One time for all reasons, so the reason itself is not stored.
7. No kind and no faction is named. No random draw.
8. **The food search does not lead back to the same door.** Its first step goes to the nearest known town building. It leaves out a building that refused this body, inside the recheck time, for any service its hunger could use. It also leaves out a building where none of the services it has shown could help this body as it is now (example: no coin and nothing to sell, and the place is an inn without work); this is read from the body's own purse and bag, nothing new is remembered. A building whose services the body has not seen yet stays a good first step. With none left the body searches unknown ground; at night it waits, as today.

## Which memory holds what

| Memory (exists) | Holds | Change |
|---|---|---|
| The refusals on the **known place** | every "no" heard at the door: service and tick | `SELL`, `WORK` and `MEAL` become values beside `BED` and `MEMBERSHIP`. The old joint value `TRADE_OR_WORK` is no longer written; a saved one counts for both until its time is over |
| The **experience of a place** (#996) | "I could not get there": blocked, or others stood on it | none |
| The **ended errand** | a buying trip and its end; the place rests 2,400 ticks | none |
| The **service refusals** on the body's navigation | a count of unpaid meals and beds, which files a blocker; about the purse, not the place | none; no choice of a place reads it |

**Both times stay.** 600 ticks is for a need: hunger cannot wait a day. 2,400 is for a wish: a trip for better gear rests the shop for a day, also after a successful buy. They never apply to the same service.

New values of an existing list, not a new field (rpg-planner is asked whether the split may be made; the rule "never another service there" needs it). The planner checks that a save with them loads without a change to the checkpoint files. Why the joint value must go: a shop that hires but has no coin to buy is "not refused" today, so a seller is sent back to it again and again; and one joint refusal bars both services (read).

**The one reader.** Selling, working, a meal, a bed and the guild hall take the nearest known place that (a) looked open, (b) showed that service, (c) was not held by an enemy **when last seen**, for sale, work and membership, (d) is not refused for that service, (e) lies within the usual limits. All tests come before "nearest". Four readers change: the choice of an inn for a meal reads no refusals today and tests the range only after it took the nearest; the sale and the work choice do not test the holder; the gear shop reads the **present** holder from afar, which a body cannot know. Buying passes the errand's rest into the same reader, as today.

## The four tickets

- **a, nearest usable inn: looks solved.** The bed choice tests reach, home range and refusal before "nearest" (read). Whether a bed is free is found at the door, on purpose. Close it with a two-inn test for sleep and for recover (I found none).
- **b, the core:** everything above.
- **c, refused purchase: looks solved** by the gear errand (#1467, later than the ticket): refused at the nearer of two shops, the body buys at the farther one, tested with two kinds. Its text wants the refusal in the service refusals; **do not build that**, it would be a second record of one fact. Left over: the present holder read from afar (goes into b).
- **d, a waiting body: PROPOSAL, not to be built before the owner's yes.** When others stand on the place, the body takes the nearest other known place for the same need, within the usual limits. The full place is passed over for the recheck time, so each is tried once per need in that time. If all are full, it waits at the nearest. It never looks from afar whether a place is free. No new field: the experience already holds the tick and the cause.

## What proves it in play

The cause is confirmed by rpg-planner-ubuntu: urban_political s43, body 14, without coin, asks the shop at (62,23) for the same sale from tick 2,233 to 3,026, health 83 to 76. It is the example for this page.

The two bodies named in the batch text are **not** examples (seen): body 19 (urban_political s42) had coin, knew no inn, and its food search stopped at the shop when night fell; body 13 (frontier_extended s42) stood there for a task it had agreed to. The search at dusk is a question of its own, raised with rpg-planner.

Scenes, real kernel, two kinds each:
1. The near shop refuses the body, an inn offers paid work: it leaves, works, is paid and **eats**. Control: the shop serves it, and it sells.
2. The near shop has one coin, a farther one has enough: it sells at the farther one.
3. A shop that hires but cannot buy: the body works there.
4. After the recheck time the first shop serves it: it sells there again.
5. The refusing shop is the only place the body knows: by day it searches elsewhere and does not come back to that door inside the recheck time.

Unit rows: each of the five services with each reason it can have; rule 3; an old save with the joint value; rule 8, both parts. Each ended visit that was not served is recorded once with place, service and reason, in the existing rejection record; it must not count towards the limit that ends a goal after repeated rejections.

Daily run, watch line: no body stands at a door that refused it for more than 50 ticks. Meals, sales and sleep per day do not fall; tiles walked do not jump.

## Not in this page

Whom a shop serves; a real queue; prices; how long eating and trading take. Those pages build on the list in rule 2: the answer is asked at the start of the act, and again at its end when the deal is settled.
