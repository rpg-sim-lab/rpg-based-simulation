---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES
artifact_type: test_plan
tags: []
---

# Test plan

In order, one at a time, none run yet:
1. tests/unit/content, tests/unit/ai (with goals), tests/unit/strategic, the guild and consumer files of tests/unit/engine.
2. tests/mechanic_scenarios/test_guild_join_through_kernel.py (all slow).
3. tests/architecture, tests/static, tests/unit/core, tests/unit/world, tests/unit/domains/campaigns.
4. The rest of tests/mechanic_scenarios with the slow tests (#1093 7709730784).
5. tests/unit/worldassembly/test_corpus_diversity.py and the grade regression: scores can move in the ten worlds with a guild.
6. The behaviour kit, with guild_join give-ups and DESTINATION_GIVEN_UP ends per body, and a full crowded_frontier run that records a join.
