---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Nothing changes:** the table of step 1, over all archetypes, is equal before and after, chosen weapon included. The state hashes of two daily worlds are equal after one day.
- **The weapon type decides,** in a test catalog: a body whose special attack is magical, for the staff, casts with a staff and gives the basic blow with sword, dagger and fists. One whose special attack lists sword and axe uses it with both, and clubs with a staff.
- **It follows the row, not the past:** the same body with another archetype row strikes in the new way at once, with reach and speed worked out again; no trace of the old one.
- **Gear choice, unit rows:** an arcane mage with the bolt keeps the staff against an iron sword; a goblin archer keeps what it has against a sword; a body whose special attack is for the sword only prefers a sword to a slightly better axe, but not to a much better one; one with sword and axe takes the better of the two; a body without a special attack chooses exactly as before.
- **Pace** (test catalog, 1.5): time between blows 1.5 times as long; a blow is never held longer than the largest pace allows; readiness stays within 0 and 100.
- **Refusals at load,** each naming file and row: a weapon without a type, a type without a basic row, a type with two, an unknown attack, strength 0, pace 0, reach 0. Control: the shipped content loads.
- **Fresh and restored:** a body just made, and one restored from an older checkpoint, have the row's reach before anything recomputes their stats.
- **Bodies without an archetype:** one row per place that makes them: reach as before.
- **Checks:** `tests/unit/content`, `tests/unit/combat`, `tests/unit/entities`, `tests/unit/progression`, `tests/unit/worldassembly`, `tests/unit/core`, `tests/integration/content`, `tests/mechanic_scenarios`, `tests/architecture`; mypy on every changed file.
