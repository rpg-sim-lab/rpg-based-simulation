---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
artifact_type: test_plan
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan

Each line is one real-kernel scene with its control; each fails on head 25f31aec1.

1. Wolf and spider, prey at 14 (or the farthest tile each perceives): sets out, kills. Control: prey just outside its senses: searches.
2. Prey with two companions at 14: the hunter does not set out more than once.
3. Prey lost during a hunt: goes to where it last noticed it, then outward. Control: a body that never perceived prey searches as today. The place is gone after arrival without prey, after 2,400 ticks, and when the prey there is judged too strong.
4. Hunt on a prey at 12, and at 9, another at 4: changes once. Another at half the travel time or more, a wounded quarry, a quarry in reach, a swing under way: does not change. Two preys at near-equal distance: no flipping.
5. Hunger 95 and an equal goblin, an equal person: attacks. Hunger 60: does not. A person at 95 does not hunt a person.
6. Carcass with only a ration beside live prey: hunts. Control: with raw meat: eats.
7. Two look targets whose order swaps as the body moves: reaches the first. A target swept or out of range on the way is chosen again.
8. Human at night below the line: no search. Above: searches, and finds the berries on the same ground next morning. Wolf and spider at night as now.

Unit: the keep test per project kind, the writer and the forgetting of "game here", every reader of all place classes leaves it out, save and load, read-only (no state changed by a step).

Files: tests/unit/ai, tests/unit/strategic, tests/unit/tactical, tests/unit/engine, tests/unit/observability, tests/unit/content, tests/architecture, mypy on changed files against the base.

After that: one run of 4,000 ticks on `frontier_living_world` seed 42 before and after: hunts begun and ended by reason, kinds alive, starvation, time per tick.
