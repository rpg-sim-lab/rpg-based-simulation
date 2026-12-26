---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON
date: 2026-12-25
tags: [testing]
---

# Plan

1. Settings file beside the batch config: activity rows and the goal names in each; generic project names; kind columns.
   - Find food: hunger. Rest and heal: fatigue, recover, recovery, rest. Fight: combat, combat_engage, defeat_enemy. Flee: combat_retreat.
   - Work, gather and trade: harvesting, harvest_resource, reach_resource, crafting, request_craft, preparation, buy_item, acquire_item,
     reach_service, career_change, change_occupation. Train: training. Guild and quests: guild, guild_join, quest, accept_quest.
   - Travel and explore: travel, town_return, return_town, exploration, reach_location, investigate,
     z_adventure_route. Talk, learn and help: social, social_engage,
     social_contract, information, information_seeking, ask_information. Other: stabilize, region_stabilization, resolve_blocker, detour and every
     unlisted name. No long-term goal: null.
   - `project_kind` decides; `objective_kind` only when the project name is missing or generic (generic: `travel`). One test with such a pair.
2. Summary per run in the shard job (`nightly_batch_record.py`), carried in `summary.json`; no workflow change. Living ticks count from tick 1,
   the death tick not counted. A record that is not whole, or stops early, reads "not measured".
3. Numbers by species (Humans, bandits included; Goblins; Orcs; Wolves; Other kinds): share of living ticks per row ("No goal" its own row), median
   tiles walked per creature per living day, different goals (the rows above, not "No goal") per body that lived a full day: median and lowest, with
   how many lived a full day; "–" for a kind with fewer than 3.
4. Report, folded section: the table with "last" for the All column, the line "No goal is not the same as idle", the two largest raw names when
   Other is over 5%, every name that is in no list with its count, and the four rows leave "Not measured yet". Runbook: what each number means; a follower carries the leader's goal.
5. Tests: built records (each number, early death, cut and missing record); criterion 2 in `test_nightly_batch_metrics.py` against live state.
6. rpg-planner answered on the groups (2026-12-25): read well, the changes above are its; the row label is "No long-term goal" (such a body can
   still eat, flee or fight). Expected, not findings: "Other" drops after PR #1352 (stabilize goes), "town_return" drops and "no goal" rises
   after PR #1365.
7. rpg-planner reads the grouping list the first real table (acceptance criterion 4).
