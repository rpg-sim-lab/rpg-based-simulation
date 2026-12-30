---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN
artifact_type: test_plan
date: 2026-12-30
tags: []
---

# Test Plan

Nothing here has been run. Expected numbers are worked out by hand from the shipped data and the plan's two new values.

## Unit
| Check | Expected |
|---|---|
| `seen_pace`: person, wolf, orc | their species' `walk_ticks` |
| `seen_pace`: injured, seen / not seen | kind x 1.4 / kind |
| `seen_pace`: heavily loaded foe | same as unloaded |
| `own_pace` and `seen_pace` of an unloaded, unhurt body | equal |
| `step_ticks` | all old rows unchanged |
| `attack_interval()` / longest | 11 / 21 |
| blows: own 1.25 against 1.0, 1.25, 1.5 | 2, 2, 0 |
| blows: own 1.75 against 1.25, 1.5 | 3, 3 |
| blows: own 1.25 against 1.75 | 0 |
| unfelt blow by band gap: weaker, equal, one, two stronger | 0.03, 0.15, 0.18, 0.2 of largest health |
| felt blow | the foe's own share of the last hit, not the whole hit |
| last hit by somebody else | the unfelt size |
| chance, rows of the plan's table | as there, to 0.01 |
| chance at 1 health against the strongest foe | above 0 |
| no way out | 0 at any loss |
| foe only near | loss 0 |
| two pursuers | the larger loss, whatever the order of ids |
| healthy body, injured foe of its kind | chance 1 |
| foe's hp, attack, readiness speed or load changed, nothing seen | same loss |
| nobody to strike | flight bids the whole danger |
| reading a decision twice | state unchanged, same result |
| data: way 0, share above 1, a missing value | refused, the file named |

Rewritten: the guard and the wolf (rows by loss in place of counted hits), row 5 of the lethal-blow file, the "no defence strike" row of `test_two_enemies.py`.

## Scene: `test_a_slowed_body_turns_to_fight_sooner.py`
`run_scenario`, real kernel, default flags, midday, open ground with a way out. Rows for a **human and a goblin** as the body; the foe is an equal of the same kind on a hostile side, adjacent, has just struck. Largest health 200 for both, last felt blow 30 (15%), attack such that a blow takes about 30, full stamina, 40 ticks.

The body's bravery and safety are chosen so that its strike weight is about 0.6 of its caution: above 0.55 (hurt), below 0.65 (hurt, pace off) and 0.77 (unhurt). The setup asserts this with `decide` in each arm, and that the bands are equal (health at least half).

| Row | Start | Expected |
|---|---|---|
| 1 treatment | 110 of 200, injured | strikes at its first decision; at the end the foe has lost health to it |
| 2 unhurt | 200 of 200 | flees at its first decision; strikes later than row 1 or not at all |
| 3 control | as row 1, injured pace 1.0 (the switch used in `test_a_badly_hurt_quarry_is_run_down.py`) | flees at its first decision |
| 4 cannot win | row 1's body at 60 of 200, foe two bands stronger and as fast, felt blow 30 | flees; at the end it is farther from its start than one step, never struck first |

Final result of every row, printed and asserted: both bodies' health, distance, first strike tick, what the body holds.

If row 4 cannot be staged with a band gap of two after the injured body's own band falls, use a gap of three; do not weaken the claim.

## Runs on the host (slot needed)
1. After run 1: `tests/unit/core`, `content`, `engine`, `tactical`, `ai`, `combat`, `movement`, `strategic`, `social`, `tests/unit/tools/test_mechanism_registry_completeness_check.py`, `tests/architecture`, type check, code health.
2. Run 2: the scenes and integration files listed in `investigation.md`, old and new code.
3. Before the PR: whole `tests/unit`, `tests/integration`, `tests/mechanic_scenarios` (with the slow ones), `tests/tools`. Collected equals run. Pinned hashes move once.
