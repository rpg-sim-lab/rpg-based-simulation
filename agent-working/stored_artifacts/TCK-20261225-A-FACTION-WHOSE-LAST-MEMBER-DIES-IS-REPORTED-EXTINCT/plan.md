---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-A-FACTION-WHOSE-LAST-MEMBER-DIES-IS-REPORTED-EXTINCT
artifact_type: plan
date: 2026-12-25
tags: [observability, faction]
---

# Plan (approved by rpg-planner-ubuntu)

1. One rule in the extractor (`extraction/faction.py`): factions that lost a living member this tick; only then count the living by `faction_id`; one event per lost faction with none, sorted; `last_death_tick` when a death was among the losses.
2. Delete the shaper block and the old rollback version. No flag: the rollback path has no version of its own, because the old one could not report anything true.
3. A body without `faction_id` is skipped.
4. Tests as in `test_plan.md`; coverage doc line.
