---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA
phase: open
date: 2026-12-01
tags: [combat, progression]
---

# TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA

## Title
Gaining XP without a level refills an armed body's health and stamina

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-12-01 on rpg-designer's class and text (drafts/rpg-designer-xp-refill-class-and-ticket.md, 0159e020). A parity divergence in core combat. HARD for M1 is the owner's question through the lead (not answered yet); no code before that.

EXECUTED by lane A (#715 7300328189, main b7ae07560, out_xp_refill.json df88752e), one staged tick per row, frequency not counted:
| row | XP | level | hp | stamina |
|---|---|---|---|---|
| A armed, kills | 0 -> 10 | 1 -> 1 | 100 -> 112 (= max) | 50 -> 100 (= max) |
| B unarmed, kills | 0 -> 10 | 1 -> 1 | 100 -> 100 | 50 -> 42 |
| C armed hit, no XP | 0 | 1 | 100 -> 100 (max 112) | 50 -> 42 |

The bodies are hand-made: max_hp 500 is re-derived to 112 in A and C, so the size of the hp change says nothing. The lead asks for the same rows on a compiled body with derived stats before any frequency or HARD claim (#715 7300356541).

## Scope
1. `ApplyPath._apply_entity_update_to_dict` refills when `update.identity.evolution_level_set is not None`; EvolutionSystem sets that field to the current level on every XP gain. Refill only when the level really rises (the test stats_dirty already uses beside it). Nothing else in derived stats changes; hp still clamps to max.

## Out of Scope
- Whether a level-up should refill (a documented source), its size, and balance. The act-proposal strip.

## Acceptance Criteria
- Rows A, B, C through the real tick, both routes: A's hp unchanged, stamina 45 + regen only after the strip; a real level-up in an armed kill still refills; an armed kill with XP and a wound in one tick; quest XP with an equipment change; an already full body unchanged; a killer that dies in the tick keeps its dead hp (class B, REPORTED). Mutant: dropping the level test fails A.
- Own job (3 worlds, s42, BASE and FIX): refills with no level, BASE > 0 in a world = exercised, FIX 0 HARD; deaths and fights REPORTED.
- Docs: Bible 01 line (XP alone restores nothing; a level-up restores health and stamina in full), parity row, divergence (Bug Fix). Pins: first differing tick named; a repin is its own owner ask.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE (found by its red-first run; order: after it)
- overlap scan: search_docs and a text search of todos for refill / full heal. Nothing open covers it.

## Related Docs
- docs/mechanics/01_entity_anatomy.md, docs/guidelines/intentional_divergences.md 2.114

## Related Stored Artifacts
- /mnt/data2/rpg-measure/act_strip/out_xp_refill.json, /mnt/data2/rpg-measure/act_strip/xp_refill_repro.py

## Related Code Areas
- src/engine/apply.py:657-690, src/engine/evolution.py:121

## Assumptions / Open Questions
- Owner: HARD for M1 (designer recommends: M1, own short branch right after the strip).

## Durable state, lifecycle and clocks
- None new.

## Problem
An armed body's kill restores its health and stamina to maximum whenever it gains XP, with no level-up.

## Approach
One condition: refill only on a real level rise.

## Revert Path
Revert the one condition.
