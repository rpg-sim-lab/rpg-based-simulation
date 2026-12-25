---
status: active
layer: simulation
authority: P2
audience: agent
tags: []
---

# Can the calendar carry several generations?

For the owner. Study of 2026-12-25 (ticket TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS). Paper and data only: no new run, no code change. The full table of time values is the ticket's investigation artifact.

## Answer
1. **Keep 2,400 ticks a day.** The calendar is not the problem. Growing up and dying of age are.
2. **Make each kind grow up and age in days, not years.** Recommended target for people: adult at 20 days, old at 100, dead of age at 120 (one calendar year).
3. **That is not enough on its own.** At the death rate seen in the last daily batch, a village dies out under every option. People must die far less often, or generations cannot follow one another.

## Today
- A person is an adult at 12 years (1,440 days, 3.46 million ticks) and dies of age at 70 years (20 million ticks). One set of values serves every species.
- Pregnancy takes 1 day and a pair can breed every 5 days. So children are born, and none ever grows up: no run gets near 3.46 million ticks.

## Options
A generation is taken as childhood plus about 3.5 days (mean wait for a conception, then pregnancy). The wait for a partner is not counted, so real generations are longer.

| | Today | A: a season and more | **B: three weeks** | C: six days |
|---|---|---|---|---|
| Adult at / dies of age at (days) | 1,440 / 8,400 | 40 / 240 | **20 / 120** | 6 / 36 |
| Ticks per generation | 3.5 million | 104,000 | **56,000** | 23,000 |
| Lengths of one daily batch run (7,200 ticks) | 481 | 14.5 | **7.8** | 3.2 |
| Computer time, one generation (typical; range) | 56 h; 26 h to 7 days | 1.7 h; 0.8 to 5 h | **55 min; 25 min to 2.7 h** | 22 min; 10 to 66 min |
| Computer time, five generations | 12 days | 8.5 h | **4.6 h** | 1.9 h |
| One full adult life: meals / sleeps | 11,500 / 4,800 | 320 / 130 | **160 / 65** | 48 / 20 |
| Birth chances per pair, if both live | hundreds | about 20 | **about 10** | about 3 |

**The meals, sleeps and birth rows assume a full life. At the death rate below an adult would live about 12 days on average, so the long adult lives in this table would not happen.**

- The daily batch starts every world afresh, so its runs do not add up: a generation needs **one** run of that length.
- Computer time uses the batch of 2026-12-24: 7,200 ticks took 3 to 21 minutes (middle 7 minutes) on a GitHub runner running two at once. It assumes a long run costs the same per tick; that is not tested.
- Meals are 2 a day and sleep cycles about 0.8 a day, from today's hunger and sleep rates.
- Fights, skills and levels: the batch does not report them per body, so no number is given. Levels come from fights, so a shorter life means lower levels; C pays most.
- Other species keep their own order (plant eaters fastest, people slowest); their values are a design step.

## Why deaths decide it
In that batch (12 worlds, 2 seeds, 3 days each), 153 of 428 townspeople died on the first day and 45 of the remaining 275 over the next two: about **8.5% a day** after the opening fights. If that rate held:

| | A | B | C |
|---|---|---|---|
| A newborn that reaches adulthood | 3% | 17% | 59% |
| Highest daily death rate that still replaces a couple | about 3% | about 4% | about 6% |

The second row is a rough model: a steady death rate, a partner at once, 1.5 children a birth, one birth per 7.5 days. It is optimistic. The rate comes from two days of one batch and from townspeople only.

## Why not fewer ticks a day
Halving the day to 1,200 ticks only halves the computer time per generation, where option B cuts it sixty times. It also changes everything counted in ticks: walking distance in a day, hunger, sleep, healing, cooldowns. Nearly all of those are written as plain tick numbers, not as parts of a day.

## Choosing between B and C
What you choose now is the direction: B, with C allowed for a test world. The exact numbers per species are a design step with rpg-designer.

- **B (recommended):** a life long enough to have a trade, friends, several fights and a family. It needs the death rate at about 4% a day or lower.
- **C:** generations can be watched within one long run sooner, and it survives a higher death rate. Lives are thin: about 20 nights and 3 chances of a child. Useful as a test world's setting.
- **A:** the richest lives, but it needs the lowest death rate of the three.

Because the values would live in data files, a test world could use C while ordinary worlds use B.

## What has to change (no work is started by this study)
1. Lifecycle values per species in data. Two places today copy the 12 and 60 year lines by hand.
2. Founders need spread starting ages. All of them start as adults of age zero, so they would grow old and die together.
3. The "young" rule (first fifth of the longest life) disagrees with the adult line and needs one definition.
4. The world-evolution chapter of the Mechanics Bible still states old thresholds.
5. Deaths: find what kills people after day one and bring it down. This is the larger part of the work. Already known: a single enemy can kill a whole town one person at a time (TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME), and defenders do not yet strike back together (town defence step B).
6. One long run on main now and then (option B: about an hour), to see a generation actually happen.

## Not measured
Births per run, fights and skill growth per body, cost per tick in a long run, and whether the death rate falls after day three.
