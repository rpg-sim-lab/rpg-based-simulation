---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS
phase: open
date: 2026-12-25
tags: []
---

# Test plan

## Kernel scenario (`tests/mechanic_scenarios`, default flags, `run_with_control`)
A human and a wolf, each with a nearly full bag, at a corpse with meat, goods and coin.
- The units that fit are taken, food first; coin taken; corpse before = taken + left.
- Control: the fitted rule replaced by all-or-nothing: the same body gets nothing.

## Unit
- Room for part of a stack; no room at all; room for everything: the result equals today's.
- Order: a body that may not eat meat ranks it with goods.
- The part-left corpse keeps its `decay_tick`, and its decay records what was left.
- Two stacks of one item and a part-taken stack: before = bag gain + left.
- Two looters of one corpse on one tick, and a looter whose bag another transfer filled that tick: the corpse is debited by the resolver's result, not by the intent.
- The same corpse with its stacks reversed gives the same take.
- A remainder nobody can fit, no coin: `can_take` False, no channel over many ticks, a second corpse on the tile is taken.
- Taboo: the refused meat stays and is not counted as room.
- Unknown item id: the known items are taken and one rejection event is raised.
- Heir behaviour unchanged (the goods tests pass after the move).
- Chest and ground item: unchanged.

## Run
Unit dirs engine, resource, ai, observability, pipeline; architecture; mechanic scenarios.
