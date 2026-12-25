---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND
artifact_type: plan
tags: [strategy]
---

# Plan (approved by rpg-planner; updated to what was built)

## Rule, one for all bodies
A flight or wander point lies inside the world (`world_extent`) and, for a body with a home range, inside that range. Regions contain neither.

## Change (`src/engine/tactical_destinations.py`)
1. `retreat_destination`: every body takes the away path (`_away_flight`): full step, then half, clamped to the world; a point that cannot be stood on gives the nearest open tile; `propose_target`; then the home region centre; else hold. `_flight_inside_region` is deleted.
2. Every candidate, home included, passes `_way_is_open`: inside the home range (`LeashService.way_in_range`, refused, never clamped) and not starting toward a nearest threat (each of the equally nearest is asked alone). It builds on #1364's nearest-threat guard; `_toward_the_threats` keeps one meaning. The open-tile search passes over refused tiles.
3. `wander_destination`: the same seeded draw, clamped into the world; None off the world or out of range. A wall tile is not checked, as before.

No per-kind branch, no new constant, no durable state. `tactical.py`, `tactical_hold.py` and `rpg_depth.py` change in comments and docstrings only.

## Rulings on the plan's questions
- Threats on two sides: hold, no sideways search.
- Guard: all bodies and candidates, home included.
- Outside the home range: hold or go home. No live body has a nonzero range today (by reading).
- Open-tile fallback: every flight.
- No `@slow` run and no SimQ re-measure. CI, one real-kernel scenario with controls, one review.
- After CI (ruling A): merge with the drop in staged-chase catches disclosed; edit the two scenes that used the region edge as a wall (standing-quarry control in the navigation test; foe out of contact and a town-goal assert in the no-town control).

## Docs
In the PR: ch04, `tactical_contract.md`, `known_limitations.md`; also #1363's text corrections (spec CLOSING BODIES bullet, chaser ticket test results). The divergence 2.66 amendment and parity wait for the milestone.

## PR body and merge ask, in plain words
A fleeing body may leave its home land and nothing pulls it back; it may flee into dangerous land (not weighed). Watch: wild bodies far from their home region; terrain deaths just after a flight. New holds between two threats are counted in the scenario tree only.

## Revert
Revert the PR (no data, no stored state).
