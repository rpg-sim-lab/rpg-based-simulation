---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP
date: 2026-12-29
tags: []
---

# Plan: leaving a fight is an ordinary step

One step, one run. Behaviour first, then the documents.

1. **Movement.** Remove the strike of a step (the group resolver, its call, the evasive exception, the felt-lethal hold and its helper module). The list of engaged hostiles at the step stays only for item 3. The step plan may be stored where it is computed again. Do not touch how long a step takes.
2. **Combat and legality.** Remove the free blow's entry point and the flag on the combat update, its merge, and the parameters that only carry it. Two readers use the flag as "judge this pair without the readiness bar" (the strike candidates and the tactical hold): give that parameter an honest name, `ignore_readiness`, on the legality check only. `resolve_multi_attack` stays if a normal group blow uses it; if nobody is left, remove it and say so.
3. **Getting away.** A body in the RETREAT mode whose step takes it out of the reach of an engaged hostile has left the fight. It writes the FLED memory and the escape record that observability turns into the ESCAPED end of an engagement, for every action style. Once per flight: only on the step that begins it, so not when the body's last step was already a retreat. Find the field that tells this without adding one; if none does, stop and report.
4. **Brain.** Remove `lethal_free_swing` from the body's inputs, its computation and its effect. A closed way out still makes the chance zero, hits since fleeing still lower it. `one_blow_from_death` of the strike side stays.
5. **Observability.** Remove the trigger reason OPPORTUNITY_ATTACK and the outcome CAUGHT_FLEEING with their catalogue rows; keep GOAL_ENGAGE.
6. **Action style.** The evasive predicate loses its readers: remove it. The style's kiting distance is not touched.
7. **Tests.** Tests that state the free blow are rewritten to state the new rule (no blow by the step), never only deleted; a test whose whole subject is gone (the lethal hold) becomes the test that the step is taken. The scene file of the flight that weighs the free swing is replaced by a new one: two kinds (wolf as pursuer of a human, orc and goblin), real kernel through `run_scenario`; a control shows the bar limits the pursuer's blows.
8. **Documents.** Bible chapter 2 (attack legality, the free-swing paragraphs, group hits, the hold rule), chapter 4 (the chance to get away, fled learning), chapter 1's cause of death sentence, the damage, combat and tactical contracts, kernel.md, world rules and their scenarios, glossary, mechanism registry and rule edges; divergence 2.343 (class Intentional Gameplay Change), notes in 2.202 and 2.204 that these parts are superseded. Durable prose names no file paths. The parity ledger waits for the milestone.

Design review: not needed; the change removes a mechanism and adds no record, shared mechanism or seam.
