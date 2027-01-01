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
| The one answer to "which skills does this body begin with": `starting_skills(offers, facts)`, built on the question the level-up already asks. It knows no source; each caller hands in its offers | 3 | every place that makes a body; 4 adds only a small function with the archetype's offers |
| The body's own magic, a field of the stat profile, found by archetype, 8 for everybody at first | 2 | 3 (the spirit's own blow); 4 sets the values |
| The estimate of strength reads the normal attack: attack of the row's sort x strength / pace | 2 | every judgement of a fight; equal to today while every row is physical, strength 1, pace 1 |
| Traits present on every founder | 1 | the requirements of skills in 3 and 4 |
| One table: every archetype, armed and unarmed, with reach, damage, time between blows, chosen weapon | 2, first step | the proof that the core changes nothing; 3 and 4 show their change in it |

**Settled for all parts**
- The special attack and the first skills follow the archetype a body names, also for a body whose numbers come from elsewhere (the heroes placed in towns). The comment in the world models that says otherwise is corrected.
- A body without an archetype gets the basic rows and nothing is stored about it. A population without an archetype whose role gives a reach above 1 is refused at load.
- The archetype's offer is asked again at a level-up, as the kind's is; the skill's own requirements still hold.
- A body keeps its archetype's own magic when its class changes, until a class row can name that too.
- The weight a hero's class puts on a weapon's Attack in the gear choice stays as it is. Removing it is a change of its own.
- If the weapon breaks during a swing, the blow lands with the row it began with. Run 3 puts the row's id into the swing's record; the rule is in the swing's plan.

**Called from outside their module:** `normal_attack_of(entity, weapon_type=None)`, `starting_skills(offers, facts)`, `natural_offers(kind)`, and the archetype's offers.

Nobody asks for the name of a kind, role or class in code. A skill and a normal attack stay two things: the normal attack is free and always ready, a skill costs and rests.

## Order and stops

1. **Founders' traits.** Small; the skills of 3 and 4 need them. It also decides who learns Fireball.
2. **The core.** First the table from today's code, then the rows and the function. STOP 1: the table, the estimates of strength and the state hashes are unchanged. The one true special attack that is physical (slash, guards and heroes) follows at once as its own commit, so that the core carries something real on the first day.
   - The table also has a row for each hero class, a broken weapon, a body whose numbers come from elsewhere, a newborn, a restored body and a survivor carried to the next world.
   - The worlds together hold an archer, a ranger, a mage, a shaman and a spirit, and run until somebody has gained a level and somebody has changed a weapon.
   - One exception, disclosed: an archer carried to the next world with empty hands has reach 1 today and gets its 3 back.
3. **Kinds strike.** Needs the core, not part 1, so it can go on if part 1 stalls.
4. **Magic users strike with magic.** Every pace is 1.0 in this bundle, with the strengths the ticket's plan names for that case.

STOP 2, after each part: its own scenes and the scene files of fights, flight, hunting and gear choice are green before the next part starts.

If the core does not hold after its first day, or the bundle passes about three days: what is sound alone is merged, the rest is planned again.

## Lane and conflicts

Birth talent and skills by nature are merged before part 1: what a skill requires exists only there. The swing edits the same blow and the same time between blows, so it is merged before part 2 starts, and the bundle takes main in before its full check. Nothing else touches the blow, reach, speed of blows or the making of bodies while the bundle is open.

## Worker runs, one step each

| Run | Step |
|---|---|
| 1 | founders' traits and Fireball's second requirement |
| 2 | the table from today's code; the rows, weapon types, own magic (8 for everybody) and refusals at load; the saved world files that hold the renamed fields are made again |
| 3 | the one function, with reach and speed worked out at making, restoring and change; what the test builder's reach means from now on |
| 4 | the worth of a weapon, the estimate of strength, the attack's id in the record, docs; STOP 1; slash |
| 5 | kinds strike: scenes, skills, traits, rows |
| 6 | kinds strike: the one answer for first skills in every place that makes a body, level-up, docs |
| 7 | magic: scenes, the values of the body's own magic, rows in place of the mages' plain ones, the staff as a club |
| 8 | magic: Fireball at a distance, first skills by archetype, a scene where a caster judges itself rightly, docs |

## The check of the whole

- All game scenes, integration, units and types once on the finished head; one fresh review of the whole difference; the design check on the finished code.
- **Worlds before and after.** The same daily worlds and seeds on the bundle's base and on its head, online (the nightly batch or the paired runs); testing-planner hears of it the day they start. We look for behaviour that is broken, not for balance: casters who never cast or walk up to strike; bodies that strike at nothing; a kind that stops hunting or is never beaten; people attacking people who did not before; fights without an end; a fall in births or meals with no cause in a fight. Shifts in who survives are listed.
- One merge ask, with the differences first.

## Risks

- The change is undone as a whole, or one part is repaired forward. The commits stay apart so that a fault can be traced to a part.
- A place that makes bodies is missed: the test that guards the start of a life names every such place.
- Saved worlds: reach and speed are worked out again for a body whose save has no own reach yet; a save that has one keeps its numbers until the next change of level, gear or wounds; a saved body keeps the skills it had.

## Design check

FIT_WITH_NOTES on the whole bundle; its ten notes are in this page. It runs once more on the finished code.
