---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS
date: 2026-12-30
tags: []
---

# Plan: only a body on the striker's side lends the ally bonus

## Summary
A blow gets a tenth more attack when a familiar body stands beside the striker. The code asks only for familiarity, so an enemy grown familiar in a long duel lends it too. The law (Bible 02) says "adjacent ally".

## Steps
### Step 1 - The condition
**File:** `src/engine/combat.py`, the bond part of the attack modifiers. The body beside the striker lends the bonus when all hold: familiar, alive and adjacent (as today); not the body being struck; of the striker's party or on its own side (`on_own_side`); not one the striker fights now (its own target, or a hit either way within the engagement hold; a friend that steps up lends at once). One small helper if code health asks for it. The loop over the bonds stays: the card branch changes it.
**Do NOT touch:** the size of the bonus, the 0.5, how familiarity grows, other readings of sides.
**Verify:** unit rows: a friend lends; the struck body does not; a second familiar enemy does not; a familiar body of another side does not.

### Step 2 - The scene
A new file in `tests/mechanic_scenarios`, with `run_scenario`: a long duel of two kinds in which every plain blow of a body does the same damage; control with a familiar friend beside the striker. The magic scene stops switching the bonus off.
**Verify:** the duel row fails on the old code; numbers in the ticket.

### Step 3 - The words
One clause in Bible 02 and in the damage formula contract if it names the bonus.

## Scope Guards
No tuning. No new setting, event, field or flag.

## Acceptance Criteria Map
| Criterion | Step |
|---|---|
| Equal blows in a long duel | 1, 2 |
| A familiar friend still lends | 1, 2 |
| The magic scene keeps the bonus on | 2 |
