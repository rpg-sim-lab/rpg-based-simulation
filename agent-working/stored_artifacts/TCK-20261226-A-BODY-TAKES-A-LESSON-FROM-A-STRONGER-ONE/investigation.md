---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE
artifact_type: investigation
tags: [cognition]
---

# Investigation — TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE

The plan's reading (main 3377b9ea76, news head dcd7a8d1c9, rpg-shop-at-the-door 2ed5ef7af7); nothing run. Built from 6ae2e62793.

- A TRAIN action exists, teaches a recipe, and nothing starts it.
- The errand step (`strategy.errand`) holds acts, ends and rests; the way table is `engine.gear_ways`; `engine.news.willing_tellers` answers who a body can ask.
- XP is applied in one place (`EvolutionSystem`), with a 1.5 well-rested multiplier.
- `engine.coin_reserve` returns None on this branch, so no coin is spent until the quests' reserve lands.
- Found on the base: `activity_settings.yaml` has no `better_gear` row, so `activity_settings()` raises for any species with a day rhythm.
