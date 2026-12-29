---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261226-A-TIE-IS-ENOUGH-AGAINST-THE-REPORTED-ATTACKER
artifact_type: test_plan
date: 2026-12-26
tags: [combat, cognition]
---

# Test Plan

Unit rows: relation at one below, tie and above; `can_overcome` still refuses a tie; `may_start_on` at a tie, weaker, without a report and unseen; `struck_my_side` between people.
The old scenario's "cannot win" controls were ties by kind belief; their bodies are now one band weaker and the premise asserts it.

## Proof Plan

### AC1: Three guards, a wild attacker one band up: strike
- level: mechanic scenario
- proof kind: differential (control arm)
- oracle source: rpg-designer ruling 2026-12-26; AGENCY-07 amendment "standing for another"; Bible ch04 section 14 (to be updated); parity ledger entry: oracle: unresolved (ledger is updated per milestone)
- expected effect: with two companions the guard is the attacker's equal and strikes; without them it does not. The attacker is a wolf: the bear has no scene of its own
- selected commands: `python -m pytest tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py`

### AC2: One guard, weaker: no blow
- level: mechanic scenario
- proof kind: differential (control arm)
- oracle source: rpg-designer ruling 2026-12-26; AGENCY-07 amendment "standing for another"; Bible ch04 section 14 (to be updated); parity ledger entry: oracle: unresolved (ledger is updated per milestone)
- expected effect: no hit by the weak guard; control: equal guard hits. 'Waits in view' is not provable (no wait action)
- selected commands: `python -m pytest tests/unit/engine/test_tie_for_ones_side.py tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`

### AC3: Attacker that struck nobody: no attack
- level: mechanic scenario
- proof kind: differential (control arm)
- oracle source: rpg-designer ruling 2026-12-26; AGENCY-07 amendment "standing for another"; Bible ch04 section 14 (to be updated); parity ledger entry: oracle: unresolved (ledger is updated per milestone)
- expected effect: no hit; control: same scene with the report hits
- selected commands: `python -m pytest tests/unit/engine/test_tie_for_ones_side.py tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`

### AC4: Raider that could eat the defender, tie: strikes
- level: mechanic scenario and unit
- proof kind: differential (control arm)
- oracle source: rpg-designer ruling 2026-12-26; AGENCY-07 amendment "standing for another"; Bible ch04 section 14 (to be updated); parity ledger entry: oracle: unresolved (ledger is updated per milestone)
- expected effect: guard opens; control with the tie rule off does not
- selected commands: `python -m pytest tests/unit/engine/test_tie_for_ones_side.py tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`

### AC5: Tie after a townsman is struck (guard), and a packmate (wolf): strikes
- level: mechanic scenario and unit
- proof kind: differential (control arm)
- oracle source: rpg-designer ruling 2026-12-26; AGENCY-07 amendment "standing for another"; Bible ch04 section 14 (to be updated); parity ledger entry: oracle: unresolved (ledger is updated per milestone)
- expected effect: defender opens; control with the tie rule off does not
- selected commands: `python -m pytest tests/unit/engine/test_tie_for_ones_side.py tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`

### AC6: Small animal, help value 0, tie: does not stand
- level: unit
- proof kind: assertion, with a body that has a help value beside it
- oracle source: rpg-designer ruling 2026-12-26; AGENCY-07 amendment "standing for another"; Bible ch04 section 14 (to be updated); parity ledger entry: oracle: unresolved (ledger is updated per milestone)
- expected effect: neither the relation nor the first blow at a tie
- selected commands: `python -m pytest tests/unit/engine/test_tie_for_ones_side.py tests/mechanic_scenarios/test_a_tie_is_enough_to_stand_for_ones_side.py tests/mechanic_scenarios/test_a_body_strikes_a_wild_creature_that_attacked_its_own_side.py`

## Anti-drift

`tests/unit/engine/test_appraisal.py` (a tie is still "cannot" for hunting), `test_side_defence.py`, `test_strike_candidates.py`.
