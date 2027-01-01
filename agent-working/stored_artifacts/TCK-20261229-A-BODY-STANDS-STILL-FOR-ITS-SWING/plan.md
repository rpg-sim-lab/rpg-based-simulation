---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING
date: 2026-12-29
tags: []
---

# Plan: the swing of a blow, on the action record

Version 5, for the owner's final rule (#1093 8178806107), after the design check (FIT_WITH_NOTES, 2026-12-29; all its points are taken in) and with the seen swing (rpg-designer, the same day). Versions 1 and 2 (hit at once, a field of its own) are dropped. Built as its own change directly after the first change of the common action record.

**In one sentence:** a blow, a shot or a direct spell is one more row and one more entry of the action record; the record keeps the time, combat lands the hit.

## 1. The rows
| Column | `blow` | Why |
|---|---|---|
| `sort` | `strike` (new) | what happens at the end: combat resolves the hit |
| `ticks` | `from_bar`, with `share: 0.5` (new) | half of the body's own time between two blows, nearest whole tick, halves up; at least 1, and a swing of one tick lands in the tick it starts; 11 gives 6, 6 gives 3 |
| `quicker_with` | none | the share follows the bar, so quickness, hunger and lost sleep count by themselves |
| `bar` | `fills` | it fills during the swing |
| `hit_share`, `hit_points` | left out | a hit never stops it |
| `stopped_by` (new) | empty; for all others `target_leaves, own_choice` | one list of what ends an action early, beside the hit numbers. Without `own_choice` the body is also not woken |
| `paid` (new) | `at_start`; `at_end` for all others | bar, stamina and a skill's own rest are taken when the swing begins |
A skill's row may name its own `swing_share`, above 0 and below 1, checked at load. The time between two blows gets one function (the ticks to fill the bar at the body's own rate, plus the tick of the blow); the choice of the blow, which works out only the wait from now, uses the same rate.

## 2. In one tick
- **Start: in the blow part, where a blow is resolved today, before anybody walks.** Not in the record's one place for actions: started after the walks, the target has often stepped away and the start would be refused. Everything is asked that is asked today: full bar, reach, sight, permission, stun, stamina, the skill's rest. Refused: no swing, the small loss of today. Taken: paid, and the record is written in the same tick's update, so the step, the push-aside and the swap of this tick already see it. As a blow does today, it may start while the time of the last step still runs. Clearing after a death or collapse stays in the one place.
- **During it.** No step, no other action, no push-aside and no swap of this body. It is not woken: what happens meanwhile is weighed when the swing is over, at once and not at its next turn.
- **Landing: in the blow part of the last tick, taken from the stored records**, not from the tasks (a busy body has none), in one order by number with the blows that start. The part needs its own trigger, because it is skipped today when no body has a request. "May start" and "land" become two functions: the landing asks only target alive and not inside a building; not permission (a wild creature's rests on facts that change within a swing), bar, reach, sight, stun or the skill's rest (corrected 2027-01-01, rpg-planner). The hit is worked out with both bodies as they are now (dodge, graze, armour). The event of the blow, the hold after a kill and the quest step belong to the landing. The body may walk from the next tick on.
- **After it the body decides at once,** also after a lost blow: the landing writes the outcome that wakes a body today after its blow. It weighs every hit taken since the swing began, not only the last tick's. Without this the rate of a standing fight would fall.
- **Lost blow.** The striker died or collapsed: the record is cleared, nothing lands, the price stays paid. The target is dead or inside: the swing goes on to its end and lands on nobody.
- Two last ticks at the same time: today's order decides, and a body killed by the earlier one lands nothing.

## 3. A swing at me that I see
The owner agreed to the swing after being told that the one attacked can start its own blow while the first swing is still coming. So a swing is an act others can see, a new threat in the sense of #1093 8171585807.
- **Wake.** On the tick after a swing starts, its target decides at once when it perceives the striker with its ordinary senses. Asleep or not noticing: it learns of it at the hit. One list of the swings begun in the last tick is made once per tick from the records and asked by target, so nobody searches the bodies around it. For a busy body it is one line in the list of events that wake it, and can be switched off there.
- **Weigh.** "This body is acting against me" (a hit, a recent step closer) gains a third sign: an open swing at me that I perceive. So the striker counts as a present threat, and may be struck back, before its first hit lands, also when it was no enemy until then. The body then strikes back, flees or goes on, by the same worths as always.
- **What today's wake already covers:** a body that does nothing else, with an enemy it counts as hostile within its own reach, every second tick. **What remains and is added here:** a striker it did not count as hostile; a busy body; a striker outside the target's own reach (an archer, a caster, a longer reach).
- A body in its own swing is not woken; it weighs this too when its swing is over.

## 4. What stays as it is
- The time between two blows, and so the rate of a fight on the spot. The first damage of a fight comes half a time later for both.
- The blow at everybody around a body stays instant and has no swing. An area spell lands on its chosen place at the end of its own cast time; built with the first one.
- Who began a fight, memory, wounds, experience: written at the landing, as today at the blow.

- **Whom a body fights** is read from its task in six places (is it engaged, the attack check, danger reports, the group's shared target, bracketing, positioning). In a swing the task is empty: one question answers it for all, the record first, then the task.

## 5. Other work it touches
- The hold beside an enemy lasts 21 ticks, the longest time between two blows today. Two landings with different shares lie further apart (0.5 then 0.9 on a weak body: 29), so its load check adds the spread of the shares in the data.
- The first change of the action record needs nothing of this: its new columns come with their defaults here.
- The graze and agility change needs nothing: a quicker bar gives a shorter swing.
- The guess of blows on the way (TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN) takes the longer gap here: about 28 ticks for a wolf after a walking person.
- No new saved field in this change (one follows with the strike bundle, see the end) and no change of the saved form: a new row and the record's own fields. A save in the middle of a swing goes on from there.
- **Event:** a swing that landed on nobody, with its reason (striker dead, striker collapsed, target dead, target inside, target gone). A landed hit is recorded already. SimQ does not see the standing.

## 6. Steps
1. Row, columns, `swing_share`, load checks; the one question for a body's target; "may start" apart from "land", with no change in play.
2. Start and landing in the blow part, its trigger, the decision after the swing, lost blows, the event.
3. The seen swing: its list, the wake, the third sign.
4. Scenes, the existing scenes that count blow ticks, Bible chapter 2, divergence.

## Added after version 5 (rpg-designer, 2026-12-31)
Landings of one tick keep the order "more left over first". Only an exactly equal leftover changes: a seeded draw for that pair and tick parts it, not the lower id. Chapter 02, "Order of blows in one tick", is corrected with it. A kill stays final within the tick.

**Built differently (step 2, 2027-01-01).** The decision after the swing reads the body's record of hits as it is: it keeps the last damaging hit only, and that hit counts as an act for 10 ticks. On a swing longer than 10 ticks (a weakened body) a hit from its first ticks is therefore not weighed as an act. Section 2's "every hit taken since the swing began" holds for swings up to 10 ticks; the limit is accepted (rpg-planner, 2027-01-01), the longest swing of today's data being about 10 ticks.

**Step 3, section 3 "Weigh" (2027-01-01).** Built: the sign, the list and the wake. Not built: a striker that was no enemy counting as a hit would (present threat, may be struck back). A fresh hit does that at two separate places (the permission, `hostility.recently_fought`; the present threat, `danger_reading.read_danger`, and there only within reach), so it waits for rpg-planner.
Built since, in run 5/6: a seen swing counts as a hit would.

**Which attack (rpg-designer, 2027-01-01).** The record keeps the id of the normal attack or skill the swing began with. The landing uses that row (sort, strength, damage marks) also when the weapon broke or was lost meanwhile. The numbers of both bodies are read as they are at the landing (section 2), so the lost weapon's own Attack no longer counts. An id the content does not know any more (an old save) falls back to the basic row of what is in the hand. The id may come in with the core of TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC, since until then there is only one normal attack; the swing's record is built so that it can take it.
