---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP
artifact_type: investigation
tags: [cognition]
date: 2026-12-25
phase: open
---

# Ambition, plan and weariness: one page for the design review before slice 5 (rpg-designer, v1, 2026-12-25)

For the design-fit reader. Design: cognition design v8, section A. Owner's condition: "leave room for extend or change, make good foundation" (#1093 8062534127). Nothing is built. Field lists are the first version only.

## Records

| Record | Holds | One writer | What ends it |
|---|---|---|---|
| **Ambition** (one per body) | kind, target, strength, adopted tick, tick of the last new thing, failed steps in a row | ambition service | target reached; given up (drawn answer); weariness above strength; death |
| **Weariness** (per ambition kind) | value and the tick of its last change | ambition service | fades to 0 and is dropped; death |
| **Plan with its steps** (one per body, active or paused) | template, steps, cursor, pause cause; per step: target, start tick of this attempt, paused time, errands used | plan_transition | done; failed and replaced; its ambition ends; death |
| **Step project** (exists) | gains a typed reference to its plan step | the existing project writers | as today; it may expire while the plan is paused, and the plan makes a new one |
| **Failed target** | which target to skip, until when | plan_transition | time (one day) |

Weariness is its own record because it must outlive the ambition it is about. It takes the place of today's boredom field.

## Seams: the only things that pass between the parts

| From, to | What passes | Replace one side alone, for example |
|---|---|---|
| Ambition to plan | kind, target, strength | slice 5 feeds a default aim from data; slice 6 swaps in real ambitions and no plan code changes |
| Plan to the goal choice | one bid, "follow my plan" | another bid formula; other goals do not know that plans exist |
| Project to plan | how the project ended, as step done, failed (reason) or paused | a new end reason is mapped in one table |
| Plan to ambition | done or failed, the reason, "something new" yes or no | C5a adds near death and kin lost as further events to the same table |
| All three draws | options, weights, seed key, one shared function | another draw rule for all three at once |

Nobody reads across: no goal scorer reads an ambition, no ambition reads a project, movement and fighting read none of them. A test should hold this by checking imports.

## What goes when these arrive
CommittedIntention, AmbitionProfile, the unused progression goal_queue, and the old boredom raises, fade and tax. Each leaves in or before the PR that replaces it, so two versions never run together.

## Room left, not filled
- Several ambitions with priority (Q1.2): the holder is a collection with limit 1 in data. No rank, vector or HELD field until then.
- Beliefs and telling (C4): a step's target is chosen by one function that asks "what do I know"; C4 changes what that function reads.
- "Told gone": one more failure reason.

## Questions for the reader
1. Failed targets: can the existing give-up record on navigation hold them, or does the plan need its own? I prefer the existing one, if it can tell a failed errand from a blocked path.
2. Is the tick of the last new thing right on the ambition, or better on weariness? I chose the ambition: the same event also raises its strength.
3. Is a collection with limit 1 leaving room, or filling it? I think it is worth it: changing one field into many later moves every saved world.
4. Do two writers (ambition service and plan_transition) in one goal pass need a fixed order? I propose plan first, then ambition, then at most one new plan in the same pass.
