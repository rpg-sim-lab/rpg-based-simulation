---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN
artifact_type: investigation
tags: []
date: 2026-12-25
phase: open
---

# Investigation: the newborn's archetype id

Read at `da8b18ed7`, not run.

## The gap
`build_newborn` builds from the species' `newborn_archetype`, and `_newborn_properties` writes no `archetype_id`. Compiled bodies carry it (`build_entity`, the compiler).

## Writing the id alone changes no answer today
`defend_weight` exists on six human archetypes only: village_worker 0.1, frontier_guard 1.0, traveling_merchant 0.1, village_blacksmith 0.3, town_healer 0.1, adventurer_hero 0.8. The newborn archetypes are village_worker (0.1, which the mechanics chapter says never clears the winner floor), hungry_wolf, goblin_raider and the others (none). So no born body answers after this change, exactly as no compiled worker or wolf answers. The fix is the precondition for TCK-20261222 (values per archetype).

## Every runtime reader of the id
| reader | today for a newborn | with the id |
|---|---|---|
| `danger_reports._defend_weight` | 0 | the archetype's weight (0.1 human, 0 others today); 0 for a CHILD by the new rule |
| `archetype_factory.declared_newborn_role` (reads the MOTHER) | default role for a born mother | a grown raider's child is a raider (closes TCK-20261126) |
| `quests` HUNT count by `target_archetype_id` | never counted | counted; no writer of that quest field was found |

Also: the property is in the canonical dict, so every run with a birth changes digest; campaigns carry properties; an old save has no id and behaves as before. `tools/rpg_measure/replay_reader.py` will label a newborn by archetype instead of kind. Occupation, faction, gear and traits are not re-derived from the id.

## New generation effect
A mother whose child is CITIZEN but whose species' newborn archetype declares MONSTER (read for the goblin archer and scout lines) passes the archetype's role to the grandchild, not the family's. Such a grandchild cannot take a job.

## Scored brain PR 2 (head b0c85c6dc)
No diff in `births.py`, `archetype_factory.py`, `danger_reports.py`, `quests.py`, the newborn tests or mechanics 05. It changes how `_seen_or_reported` filters a reported attacker, so the scenario must hold on both.

Not checked: every replay and checkpoint loader; whether any golden digest includes a birth.
