---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED
phase: open
date: 2026-12-02
tags: []
---

# TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED

## Title
No gate-world body carries a weapon or armour, so durability, wear, repair and weapon stats are unexercised by the gate

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-12-02, from rpg-designer's ruling on the XP-refill smoke (drafts/rpg-designer-xp-refill-smoke-not-exercised-ruling.md 910618e7) and rpg-planner's read (INSPECTED, not executed per body):
- In crowded_frontier s42 at 1000 ticks, the own-job spy saw 0 equipment updates among 22,986 entity updates, with 338 hp deltas and 17 combat deaths. Smoke reader: refill_kit/smoke_1000/smoke_reader.out d8e497eb.
- EquipmentComponent's slots default to {} (src/core/state.py). No world-build path sets slots: the compiler and archetype_factory leave them empty or copy them. Only an in-run equip (auto_equip, src/domains/progression/resolver.py) writes them, and the run had none.
- So weapon wear (src/engine/combat.py _get_durability_decay), armour wear, repair, and weapon atk bonuses are never exercised by the gate worlds. The levelling and combat depth they carry is invisible to the gate.

## Scope
1. Confirm by data: the XP-refill kit v3's armed_body_ticks and main_hand_body_ticks over the three gate worlds at 5000 t (report-only, its own S9).
2. A rule question for rpg-designer and the owner: should bodies start with what their role and kind would carry (a declared loadout in content), or acquire gear only in-run? Owner-level; options with a recommendation.
3. Then a fix ticket per the answer.

## Out of Scope
- Balance of weapon values.

## Acceptance Criteria
- The armed counts are recorded per gate world, and the owner's answer on loadouts is recorded.

## Related Tickets
- TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA (where this was found)
- TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR, TCK-20261201-AN-AOE-ATTACK-WEARS-NO-WEAPON (wear rules; unexercised in the gate either way)

- TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE: when gear lands, heroes' rows describe their gear and lose `archetype_label_only`; scouts keep it while TCK-20261001 (stats) is open. Owed by this ticket, and it does not wait for the flag: no body takes worn gear from a row today on either path, so this work adds one new part, worn gear of the row, applied to every body whose row declares it, flagged or not; the flag keeps covering stats, goods, traits and profiles.

## Related Docs
- docs/mechanics/02_combat_laws.md (durability decay)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/refill_kit/smoke_1000/

## Related Code Areas
- src/engine/combat.py, src/core/state.py (EquipmentComponent), src/domains/progression/resolver.py, src/worldbuilding/compiler.py

## Assumptions / Open Questions
- Whether other worlds (lifecycle_full_coverage, campaign) arm bodies: not checked.

## Durable state, lifecycle and clocks
- To be stated at plan time.

## Problem
A combat and levelling layer exists in code but no gate world reaches it.

## Approach
Count first, then an owner rule on starting loadouts, then a fix.

## Revert Path
No code yet.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Ruling 2026-12-25
Guards, adventurers and raiders start with the plain gear of their role; townspeople and animals with none. Its own PR, after scored brain PR 2. (Owner, #1093 8067514804.)
