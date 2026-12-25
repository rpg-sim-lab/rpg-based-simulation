---
status: active
layer: world
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE
phase: open
date: 2026-12-25
tags: []
---

# Test plan

## Kernel scenario (`tests/mechanic_scenarios`, real kernel, default flags, `run_with_control`)
A killed human (bone 1), spider (silk 1), slime (slime_gel 1) and spirit (nothing), each with its meat or none as on main.
- A looter takes the stacks; nobody's meal removes a yielded item.
- An untouched corpse: at decay, made = `RESOURCE_DECAYED` quantity per item, and no ground item of one.
- Nearly full bag: per the section 4 ruling; corpse before = taken + left, with two stacks of one item.
- Control: every `yields` empty: no stack, no event, same corpse items as meat plus carried goods.

## Unit
- Every species in the approved table: the stacks `body_yield` returns (data test against the table); lizardfolk, troll and undead replace their body's list.
- Load check refuses an unknown id, an item without `quantity_by_size` or `rots_with_corpse`, a food item.
- Rising a corpse that holds bone writes `RESOURCE_DECAYED` with cause risen.
- Static: no species or body id string in `carcass.py`.

## Once, recorded in the ticket
All `yields` emptied: state hash of one plain world run equals the base (criterion 2), with the yields restored as the differing control.

## Run
Unit dirs engine, resource, content, world, observability; architecture; mechanic scenarios. Changed pins: old and new to rpg-planner before editing.
