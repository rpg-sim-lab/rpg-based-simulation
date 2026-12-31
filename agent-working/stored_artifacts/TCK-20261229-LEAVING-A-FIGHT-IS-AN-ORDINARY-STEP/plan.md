---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP
date: 2026-12-29
tags: []
---

# Plan: leaving a fight is an ordinary step

One step, one run. Behaviour first, then the documents.

1. **Movement.** Remove the strike of a step (the group resolver, its call, the evasive exception, the felt-lethal hold and its helper module). The list of engaged hostiles at the step stays only for item 3. The step plan may be stored where it is computed again. Do not touch how long a step takes.
2. **Combat and legality.** Remove the free blow's entry point and the flag on the combat update, its merge, and the parameters that only carry it. Two readers use the flag as "judge this pair without the readiness bar" (the strike candidates and the tactical hold): give that parameter an honest name, `ignore_readiness`, on the legality check only. `resolve_multi_attack` stays if a normal group blow uses it; if nobody is left, remove it and say so.
3. **Getting away (rpg-designer, 2026-12-29).** The memory is written when the flight has ended WELL, not when it starts: a caught body must not learn that running works. The end already exists: the brain's held flight names the bodies it runs from. When the brain's new choice no longer names one of them (the flight ended, or goes on from fewer), and the deciding body is alive and does not perceive that one as on it or coming for it (the standing the danger reading gives, no second judgement), it got away from that one: write the FLED memory about it and the escape record that observability turns into the ESCAPED end, both in the brain's own typed update. If that body died, or the held flight ends because the two are fighting again, nothing is written. For every body and action style. No new stored field. The step in movement writes neither any more; the merge note in the movement phase that exists for that write goes if nothing else needs it.
4. **Brain.** Remove `lethal_free_swing` from the body's inputs, its computation and its effect. A closed way out still makes the chance zero, hits since fleeing still lower it. `one_blow_from_death` of the strike side stays.
5. **Observability.** Remove the trigger reason OPPORTUNITY_ATTACK and the outcome CAUGHT_FLEEING with their catalogue rows; keep GOAL_ENGAGE.
6. **Action style.** The evasive predicate loses its readers: remove it. The style's kiting distance is not touched.
7. **Tests.** Tests that state the free blow are rewritten to state the new rule (no blow by the step), never only deleted; a test whose whole subject is gone (the lethal hold) becomes the test that the step is taken. The scene file of the flight that weighs the free swing is replaced by a new one: two kinds (wolf as pursuer of a human, orc and goblin), real kernel through `run_scenario`; a control shows the bar limits the pursuer's blows.
8. **Documents.** Bible chapter 2 (attack legality, the free-swing paragraphs, group hits, the hold rule), chapter 4 (the chance to get away, fled learning), chapter 1's cause of death sentence, the damage, combat and tactical contracts, kernel.md, world rules and their scenarios, glossary, mechanism registry and rule edges; divergence 2.343 (class Intentional Gameplay Change), notes in 2.202 and 2.204 that these parts are superseded. Durable prose names no file paths. The parity ledger waits for the milestone.

Design review: not needed; the change removes a mechanism and adds no record, shared mechanism or seam.

Changed in the repair after review: the escape record of item 3 is one property holding the tick and the fled ids (a property equal to the stored one is dropped, so a fixed value was recorded only once per body); the two group-hit fields of the combat update are removed, as nothing wrote them.
