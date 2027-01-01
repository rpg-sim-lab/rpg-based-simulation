---
status: active
layer: world
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261201-A-BODYS-DEFAULT-HEIR-CAN-BE-AN-ENEMY-THAT-STRUCK-IT
date: 2027-01-01
tags: [lifecycle]
---

# Plan: someone on bad terms with the dead does not inherit

Owner: #1093 8067514804, point 5. Limit and its reach: rpg-designer, 2027-01-01. Divergence 2.359. One worker run.

## The rule
The heir is found as today, but a creature the dead body held a feeling below `heir_feeling_min` about is never the heir, whether chosen or named beforehand. A named one below the limit counts as not named, and the choice goes on. The next best on good terms inherits; with none, no heir is set and the goods stay with the body. Exactly the limit may inherit. No card, or a card without a feeling, is not bad terms. Only the dead body's feeling counts. Who does not inherit gets no feud and no dying wish, because both follow the heir.

There is no extra test for the killer, a grudge or a sworn enemy: each blow already lowers the feeling.

## Code
1. `data/content/social/creature_card_settings.yaml`: `heir_feeling_min: 0.0` and one comment line. `CreatureCardSettingsDefinition` (`src/content/settings_schema.py`): the field, from -1 to 1, strict where its neighbours are. `CreatureCardSettings` (`src/content/creature_card_settings.py`): the field. The data stays the only default.
2. `src/systems/lifecycle_systems/lifecycle.py`: one helper that says whether the dead body was on bad terms with a creature, asked by `_select_default_heir` in its candidate filter and by `_apply_death` for a named heir. Score, tie-break and the order of a death stay. `_apply_death` keeps within its length ceiling.
A barred named heir with nobody else: `heir_entity_id` stays as it was named (nothing in the game names one, and no live reader looks at it); nothing moves.

No new saved field, state-hash version or random draw; no kind named. No design-fit review: no new record of state, shared mechanism or seam between domains.

## Files
The three `src` files above, the data file, `docs/mechanics/05_world_evolution.md`, `docs/guidelines/intentional_divergences.md`, `docs/parity_ledger/social_narrative.yaml` (law text already in the plan commit), generated tables their tests ask for, tests. Nothing else in `src`.

## What changes in play
Who struck a body no longer inherits from it. More goods lie on bodies for a looter. SimQ coverage: adds none; the heir is already in the death record.

## Revert
Revert the PR. Nothing saved differs.
