---
status: active
layer: engine
authority: P1
audience: developer
---

# Authoritative Combat Contract

This document defines the explicit legality and outcome rules for combat interactions in the `src` engine.

## 1. Combat Legality Rules

A combat interaction is considered **LEGAL** if and only if all following conditions are met:

| Rule | Condition | Failure Reason |
| :--- | :--- | :--- |
| **State Validity** | Attacker and Target must be `active` and `alive`. | `ATTACKER_INCAPACITATED` / `TARGET_INCAPACITATED` |
| **Identity** | Attacker ID must not equal Target ID. | `SELF_ATTACK_ILLEGAL` |
| **Faction** | Attacker and Target must belong to different factions. | `FRIENDLY_FIRE_ILLEGAL` |
| **Range** | Manhattan distance must be <= `attacker.combat.range`. | `OUT_OF_RANGE` |

## 2. Combat Resolution Formula

The engine uses the **Pillar 3: Fractional Armor Mitigation** model for all direct combat.

- **Formula**: `damage = atk * (atk / (atk + def * 2.0 + 1.0))`
- **Minimum Damage**: 1 (Unless special immunity applies).
- **Determinism**: All calculations use `float` precision and are truncated to `int` at the final step. `atk` and `def` themselves hold fractions; the derivation rounds them to six decimals against computer noise.

## 3. Outcome Classification

Combat results are emitted as `CombatUpdate` objects with specific semantic kinds:

| Kind | Trigger Condition | Side Effects |
| :--- | :--- | :--- |
| **SURVIVE** | Target HP > 0 after damage. | HP reduction applied. |
| **DEFEAT** | Target HP <= 0 AND `is_lethal=False`. | `active=False`, `alive=False`. Non-permanent. |
| **KILL** | Target HP <= 0 AND `is_lethal=True`. | `active=False`, `alive=False`. Permanent removal. |

## 4. Leaving a Fight

- **No free blow**: a step away from an adjacent enemy draws no attack. Every attack is paid from the attacker's readiness bar.
- **Getting away**: a flight that ended well is noticed by the decision, not by movement (chapter 2 of the Mechanics Bible, "Action Legality & the Readiness Gate").

## 5. Known Divergences / Exclusions
- **Evasion**: Every blow lands. `evasion` is the chance that it only grazes, by a keyed draw (Mechanics Bible 02).
- **LoS**: Line-of-sight obstructions are not yet enforced in the legality service.
- **Critical Hits**: There are none.
