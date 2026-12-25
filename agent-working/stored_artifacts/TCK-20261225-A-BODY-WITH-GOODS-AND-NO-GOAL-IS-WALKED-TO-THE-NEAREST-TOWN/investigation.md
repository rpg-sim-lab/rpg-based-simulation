---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN
artifact_type: investigation
phase: open
date: 2026-12-25
tags: [strategy]
---

# Investigation

By reading, on main 859499e69 (inspected, not executed, unless said otherwise).

## Writers removed
- The fast path and the bridge path of the strategic pass each wrote a walk to the nearest town tile for any carrier with no other navigation update.
- The redirection pass had a third "return to town" step of the same shape.

## What still brings a carrier to town
- The TOWN_RETURN goal, and only for a bag filled past half.
- The sell step of a HUNGER goal.
- Standing on a town tile sells and stores nothing: it gives a 1 HP heal and lets perception learn shops. Home storage deposit has no caller.
- So a fed, rested, healthy carrier with a bag under half full now stays where it is until some goal sends it.

## REGROUP writers left
- The group regroup in the tactical layer (moving toward allies). It is kept.

## Seen on the way
- A compiled goblin carrying one token was walked from the wilds to a human town tile (traced on main, q560).
- A goal to sell or store goods for an under-half bag does not exist; filed as TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM by rpg-planner.
