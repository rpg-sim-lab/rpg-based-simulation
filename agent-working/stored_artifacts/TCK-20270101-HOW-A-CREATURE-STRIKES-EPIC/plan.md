---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC
artifact_type: plan
date: 2027-01-01
tags: []
---

# One plan for the bundle

The plans of the four tickets stay the design. This page says only what they share, in what order they are built, and how the whole is checked.

## What a watcher sees afterwards

- What a body holds decides its ordinary blow. A mage with a staff casts at a distance; a warrior uses the same staff as a club.
- Wolves, spiders, lizardfolk, orcs, undead and spirits have a strong blow of their own besides the ordinary one.
- A body placed at the start of a world has the traits of its type, as one born or spawned later has.

## What the parts share

| Shared piece | Built in | Read by |
|---|---|---|
| The rows of normal attacks and the one function that picks a body's row | 2 | the blow, reach, speed, gear choice; 4 |
| The one answer to "which skills does this body begin with" | 3 | every place that makes a body; 4 adds the archetype as a source |
| Traits present on every founder | 1 | the requirements of skills in 3 and 4 |
| One table: every archetype, armed and unarmed, with reach, damage, time between blows, chosen weapon | 2, first step | the proof that the core changes nothing; 3 and 4 show their change in it |

Nobody asks for the name of a kind, role or class in code. A skill and a normal attack stay two things: the normal attack is free and always ready, a skill costs and rests.

## Order and stops

1. **Founders' traits.** Small; the skills of 3 and 4 need them. It also decides who learns Fireball.
2. **The core.** First the table from today's code, then the rows and the function. STOP 1: the table and the world hashes are unchanged. The one true special attack that is physical (slash, guards and heroes) follows at once as its own commit, so that the core carries something real on the first day.
3. **Kinds strike.**
4. **Magic users strike with magic.** Every pace is 1.0 in this bundle, with the strengths the ticket's plan names for that case.

STOP 2, after each part: its own scenes and the scene files of fights, flight, hunting and gear choice are green before the next part starts.

If the core does not hold after its first day, or the bundle passes about three days: what is sound alone is merged, the rest is planned again.

## Lane and conflicts

The swing edits the same blow and the same time between blows, so it is merged before part 2 starts, and the bundle takes main in before its full check. Nothing else touches the blow, reach, speed of blows or the making of bodies while the bundle is open.

## Worker runs, one step each

| Run | Step |
|---|---|
| 1 | founders' traits and Fireball's second requirement |
| 2 | the table from today's code; the rows, weapon types and refusals at load |
| 3 | the one function, with reach and speed worked out at making, restoring and change |
| 4 | the worth of a weapon, the attack's id in the record, docs; STOP 1; slash |
| 5 | kinds strike: scenes, skills, traits, rows |
| 6 | kinds strike: the one answer for first skills in every place that makes a body, level-up, docs |
| 7 | magic: scenes, body's own magic in the stat profiles, rows, the staff as a club |
| 8 | magic: Fireball at a distance, first skills by archetype |
| 9 | magic: the estimate of strength reads the normal attack; docs |

Until run 9 a druid or a spirit judges itself by its physical attack and may run instead of casting. If a caster's scene fails for that reason in run 7 or 8, the first step of run 9 moves forward; the scene is not bent (rpg-designer).

## The check of the whole

- All game scenes, integration, units and types once on the finished head; one fresh review of the whole difference; the design check on the finished code.
- **Worlds before and after.** The same daily worlds and seeds on the bundle's base and on its head, online (the nightly batch or the paired runs); testing-planner hears of it the day they start. We look for behaviour that is broken, not for balance: casters who never cast or walk up to strike; bodies that strike at nothing; a kind that stops hunting or is never beaten; people attacking people who did not before; fights without an end; a fall in births or meals with no cause in a fight. Shifts in who survives are listed.
- One merge ask, with the differences first.

## Risks

- The change is undone as a whole, or one part is repaired forward. The commits stay apart so that a fault can be traced to a part.
- A place that makes bodies is missed: the test that guards the start of a life names every such place.
- Saved worlds: reach and speed are worked out again when a body is restored; a saved body keeps the skills it had.
