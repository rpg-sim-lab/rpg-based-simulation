---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES
artifact_type: plan
tags: []
---

# Plan

1. guild_settings.yaml: `join_utility` 26, new `visit_utility` 25; schema field; `GuildNeedScorer` reads it.
2. `guild_settings()` refuses join <= visit; `behavior_consumers` runs it when a catalog is installed.
3. Scenario tests: the join with the visit ON, join then visits, mid-visit, no guild, and the unreachable hall (strict xfail citing the general ticket).
4. Text: scorer docstring, flag comment, corpus comments, ch07 section 7, SOC-282, STRAT-248, divergence 2.NN.

Out: the general give-up rule; the join scorer's behaviour for an unreachable hall.
