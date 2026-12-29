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

Version 3, for the owner's final rule (#1093 8178806107). Versions 1 and 2 (hit at once, a field of its own) are dropped. Built as its own change directly after the first change of the common action record.

**In one sentence:** a blow, a shot or a direct spell is one more row and one more entry of the action record; the record keeps the time, combat lands the hit.

## 1. The rows
| Column | `blow` | Why |
|---|---|---|
| `sort` | `strike` (new) | what happens at the end: combat resolves the hit |
| `ticks` | `from_blows`, with `share: 0.5` (new) | half of the body's own time between two blows, nearest whole tick, at least 1; 11 gives 6, 6 gives 3 |
| `quicker_with` | none | the share follows the bar, so quickness, hunger and lost sleep count by themselves |
| `bar` | `fills` | it fills during the swing |
| `hit_share`, `hit_points` | left out | a hit never stops it |
| `stops_when_target_leaves` | `no` (new column; `yes` for all others) | reach is asked at the start only |
| `committed` | `yes` (new column; `no` for all others) | the body cannot drop it for another choice |
| `price` | `at_start` (new column; `at_end` for all others) | bar, stamina and a skill's own rest are taken when the swing begins |
A skill's row may name its own `swing_share`, above 0 and below 1, checked at load. The time between two blows comes from the one function that already tells it for the choice of the blow.

## 2. In one tick
- **Start.** The brain's choice of a blow is a request like any other. At the start everything is asked that is asked today: full bar, reach, sight, permission, stamina, the skill's rest. Refused: no swing, the small loss of today. Taken: price paid, record written with the target, the skill in `what`, and the last tick. Like every action it starts only when the last step's time is over.
- **During it.** No step, no other action, no push-aside and no swap of this body. It is not woken: what happens meanwhile is weighed when the swing is over, at once and not at its next turn.
- **Landing.** In the blow part of the last tick, where blows are resolved today, in today's order, so blows of several bodies at one target, "a dead body does nothing" and the credit for a kill keep their one place. Asked again: target alive, not inside a building, still allowed to be attacked. Not asked: bar, reach, sight. Then the hit is worked out with both bodies as they are now (dodge, graze, armour), and the record is cleared. The body may walk from the next tick on.
- **Lost blow.** The striker died or collapsed: the record is cleared, nothing lands, the price stays paid. The target is dead, inside or no longer allowed: the swing goes on to its end and lands on nobody.
- Two last ticks at the same time: today's order decides, and a body killed by the earlier one lands nothing.

## 3. What stays as it is
- The time between two blows, and so the rate of a fight on the spot. The first damage of a fight comes half a time later for both.
- The blow at everybody around a body stays instant and has no swing. An area spell lands on its chosen place at the end of its own cast time; built with the first one.
- Who began a fight, memory, wounds, experience: written at the landing, as today at the blow.

## 4. Other work it touches
- The first change of the action record needs nothing of this: its new columns come with their defaults here.
- The graze and agility change needs nothing: a quicker bar gives a shorter swing.
- The guess of blows on the way (TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN) takes the longer gap here: about 28 ticks for a wolf after a walking person.
- No new saved field and no change of the saved form: a new row and the record's own fields. A save in the middle of a swing goes on from there.
- **Event:** a swing that landed on nobody, with its reason (striker dead, striker collapsed, target dead, target inside, not allowed any more). A landed hit is recorded already. SimQ does not see the standing.

## 5. Steps
1. Row, columns, `swing_share`, load checks; start and price through the record.
2. Landing in the blow part, lost blows, the event.
3. Scenes, the existing scenes that count blow ticks, Bible chapter 2, divergence.
