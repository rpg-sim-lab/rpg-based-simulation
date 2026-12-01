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
Filed by rpg-planner on 2026-12-01 on rpg-designer's class and text (drafts/rpg-designer-xp-refill-class-and-ticket.md, 0159e020). A parity divergence in core combat. The owner answered it: M1, after the strip (below).

EXECUTED by lane A (#715 7300328189, main b7ae07560, out_xp_refill.json df88752e), one staged tick per row, frequency not counted:
| row | XP | level | hp | stamina |
|---|---|---|---|---|
| A armed, kills | 0 -> 10 | 1 -> 1 | 100 -> 112 (= max) | 50 -> 100 (= max) |
| B unarmed, kills | 0 -> 10 | 1 -> 1 | 100 -> 100 | 50 -> 42 |
| C armed hit, no XP | 0 | 1 | 100 -> 100 (max 112) | 50 -> 42 |

The bodies in that table are hand-made: max_hp 500 is re-derived to 112 in A and C, so the size of that hp change says nothing.

EXECUTED on a compiled frontier body with derived max_hp (#715 7300418150, out_compiled_refill.json 36ad7ad0; an armed non-lethal hit left max_hp 100 unchanged): A' armed kill hp 50 -> 100, stamina 50 -> 100, level 1 -> 1; B' unarmed 50, 42; C' armed non-lethal 50, 42; D' a real level 50 -> 111 (max 111), stamina 100 (documented, kept). One staged tick each; frequency not counted.

CORRECTION (designer 1999b585): the trigger is wider than XP: ANY identity update on the body in a tick whose stats are recalculated (weapon wear, a wound it takes, an attribute change). EvolutionSystem writes evolution_level_set for any identity update (evolution.py:37). Executed: XP (A', A) and a landed skill's cooldown (S1, stamina only). By reading, not executed: creature territory maturity (creature_territory.py:86), AP allocation, a role change, a learned recipe; a body wounded in the tick it also has an identity update goes to max hp after the hit. The fix is the same one condition.

Owner "M1, after the draft fix (Recommended)", #715 7300561524 (ask cfb0f713): one condition (refill only when the level really rises); the level-up refill stays; its own short branch after the strip lands; red and green in one tick; each repin a separate owner ask; it doesn't hold the strip. The plan must say which code-read triggers (role change, AP spend, territory maturing, a wounded body with such an update) the one condition covers; anything wider comes back to the owner. No code before the strip lands.

## Scope
1. `ApplyPath._apply_entity_update_to_dict` refills when `update.identity.evolution_level_set is not None`; EvolutionSystem sets that field to the current level on every XP gain. Refill only when the level really rises (the test stats_dirty already uses beside it). Nothing else in derived stats changes; hp still clamps to max.

## Out of Scope
- Whether a level-up should refill (a documented source), its size, and balance. The act-proposal strip.

## Acceptance Criteria
- Also: a landed armed skill leaves hp and stamina as the act left them; a body wounded in a tick with an identity update keeps the wound's hp. The own job's refill counter judges "no level gained" whatever the trigger, split by trigger kind (XP, cooldown, other).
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
- Which code-read triggers the one condition covers: the plan.

## Durable state, lifecycle and clocks
- None new.

## Problem
An armed body's kill restores its health and stamina to maximum whenever it gains XP, with no level-up.

## Approach
One condition: refill only on a real level rise.

## Revert Path
Revert the one condition.
