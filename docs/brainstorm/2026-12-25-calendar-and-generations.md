---
status: active
layer: simulation
authority: P2
audience: agent
tags: []
---

# Can the calendar carry several generations?

For the owner. Study of 2026-12-25 (ticket TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS). Paper and data only: no new run, no code change. The full table of time values is the ticket's investigation artifact.

## For the owner
A person's whole life would be 120 days, one calendar year, instead of the 70 years you chose in September. You could watch someone be born, grow up, work, have a family, grow old and die.

This makes generations possible; it does not make them happen. Today people die too fast, and nobody feeds the children.

## Answer
1. **Keep 2,400 ticks a day.** The calendar is not the problem. Growing up and dying of age are.
2. **Make each kind grow up and age in days, not years.** Recommended for people (option B): adult at 20 days, old at 100, dead of age at 120. This **replaces the ages you confirmed on 2026-09-04** (adult 12, old 60, dead 70 years; TCK-20260904-TEMPORAL-FANTASY-YEAR-AGING-MIGRATION). A whole life would be one calendar year, so age is told in days and life stages, not years.
3. **That is not enough on its own.** At the death rate seen in the last daily batch, a village dies out under every option.

## Today
- A person is an adult at 12 years (1,440 days, 3.46 million ticks) and dies of age at 70 years (20 million ticks). One set of values serves every species.
- Pregnancy takes 1 day and a mother can conceive again 5 days after a birth (the father 5 days after the conception). So children are born, and none ever grows up: no run gets near 3.46 million ticks.

## Options
A generation is childhood plus about 3.5 days, not counting the wait for a partner.

| | Today | A: a season and more | **B: three weeks** | C: six days |
|---|---|---|---|---|
| Adult at / dies of age at (days) | 1,440 / 8,400 | 40 / 240 | **20 / 120** | 6 / 36 |
| Ticks per generation | 3.5 million | 104,000 | **56,000** | 23,000 |
| Computer time, one generation (typical; range) | 56 h; 26 h to 7 days | 1.7 h; 0.8 to 5 h | **55 min; 25 min to 2.7 h** | 22 min; 10 to 66 min |
| One full adult life: meals / sleeps | 11,500 / 4,800 | 320 / 130 | **160 / 65** | 48 / 20 |
| Birth chances per pair, if both live | hundreds | about 20 | **about 10** | about 3 |

**The meals, sleeps and birth rows assume a full life. At the death rate below an adult would live about 12 days on average, so the long adult lives in this table would not happen.**

- The daily batch (7,200 ticks) starts every world afresh: a generation needs **one** long run.
- Computer time uses the batch of 2026-12-24: 7,200 ticks took 3 to 21 minutes (middle 7 minutes) on a GitHub runner running two at once. It assumes a long run costs the same per tick (not tested).
- Levels, from the XP rules at 40 XP a fight: level 5 takes about 43 fights and level 10 about 278. In B's 80 adult days that is one fight every two days, or 3.5 a day. The batch does not count fights per body. C's short life is never evidence about levels, friendship or family.

## Why deaths decide it
In that batch (12 worlds, 2 seeds, 3 days each), 153 of 428 townspeople died on the first day and 45 of the remaining 275 over the next two: about **8.5% a day** after the opening fights. If that rate held:

| | A | B | C |
|---|---|---|---|
| A newborn that reaches adulthood, at 8.5% a day | 3% | 17% | 59% |
| Highest daily death rate that still replaces a couple | about 1.7 to 2.5% | about 2 to 3.5% | about 2.5 to 4.5% |

The second row is a rough model with a steady death rate, 1.03 children a birth (a person has twins 3 times in 100) and one birth every 7.5 to 8.5 days (1 day of pregnancy, 5 days of waiting, then about 1.25 to 2.5 days to conceive, depending on whether both parents or one are fed). The low end assumes a couple breeds only while both live; the high end assumes a widowed parent finds a new partner at once. Both assume the first partner is found at once, so the real limits are lower. The rate comes from two days of one batch and from townspeople only.

## Why not fewer ticks a day
A 1,200-tick day only halves the computer time per generation, where B cuts it sixty times, and it changes everything written in ticks: walking distance, hunger, sleep, healing, cooldowns.

## Choosing between B and C
What you choose now is the direction: B, with C allowed for a test world. The exact numbers per species are a design step with rpg-designer.

- **B (recommended):** a life long enough to have a trade, friends, several fights and a family. It needs the death rate at about 2% a day or lower to be safe.
- **C:** generations can be watched within one long run sooner, and it survives a somewhat higher death rate. Lives are thin: about 20 nights and 3 chances of a child. Useful only as a test world's setting.
- **A:** the richest lives, and it needs the lowest death rate of the three.

Because the values would live in data files, a test world could use C while ordinary worlds use B.

## What has to change (no work is started by this study)
1. Lifecycle values per species in data. Two places today copy the 12 and 60 year lines by hand.
2. Founders need spread starting ages. All of them start as adults of age zero, so they would grow old and die together.
3. The "young" rule (first fifth of the longest life) disagrees with the adult line and needs one definition.
4. The world-evolution chapter of the Mechanics Bible still states old thresholds.
5. Deaths: find what kills people after day one and bring it down. This is the larger part of the work. Already known: a single enemy can kill a whole town one person at a time (TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME), and defenders do not yet strike back together (town defence step B).
6. The age of death varies per body (seeded, about 10 to 15% either side, the range in data), or litter mates all die on one tick.
7. Children get hungry like adults and no feeding by parents was found, so TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG belongs with this.
8. If deaths do fall, B's 12 or so children per couple are too many, so birth spacing is set together with the death rate.
9. One long run on main now and then (option B: about an hour), to see a generation actually happen.

## Not measured
Births per run, fights and skill growth per body, cost per tick in a long run, whether the death rate falls after day three, and how many pairs of people ever reach the friendship line (0.8 both ways) needed to have children. The batch's records hold no sentiment, so that count cannot be taken from them.
