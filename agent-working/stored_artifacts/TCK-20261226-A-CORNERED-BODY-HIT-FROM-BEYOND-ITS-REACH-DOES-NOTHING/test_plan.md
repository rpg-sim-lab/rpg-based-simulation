---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING
artifact_type: test_plan
tags: [combat, cognition]
---

# Test plan

## Proof Plan
- level: mechanic scenario, real kernel, a region in every scene; no world-scale run
- proof kind: paired arms on one staged scene, the control being only the old reach test restored
- oracle source: the ticket's acceptance rows and the rpg-designer ruling of 2026-12-26
- expected effect: widened closes in on the archer where the control does nothing; the way-out, walked-out, beside-and-at-range and melee rows are the same in both arms; a walled body never moves
- selected commands: the host kit run_cornered_v2.sh (collect-only first, code health, mypy gate, the new file, tests naming decide, tests/mechanic_scenarios, tests/architecture)

## Rows
All in `tests/mechanic_scenarios/test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel.py`, for a wolf and a townsperson.
- world's edge, equal archer: decisions recorded, at most two changes, closes in
- way out: first decision is flight
- archer two bands stronger: still closes in, at most two changes
- archer walked out of range (staged where it has walked to and held there by blocked tiles): no flight or strike
- one beside and one at range, walled in on every side: the one beside is struck first
- walled in by blocked tiles: never moves, at most one comparison a tick
- melee attacker: the same decisions in both arms while it is in reach
- way out (control: any flight point counts): 3 tiles from the edge turns and fights; 8 tiles flees; no strike possible still runs (wolf only); a point clearing one of two attackers is none

## Not covered
"No endless replanning" is bounded only by the comparison count; path searches are not counted.
