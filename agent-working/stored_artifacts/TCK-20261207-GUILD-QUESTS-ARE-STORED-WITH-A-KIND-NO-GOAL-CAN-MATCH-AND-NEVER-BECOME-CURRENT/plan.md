---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT
artifact_type: plan
tags: []
---

# Plan: the two quest record defects

Written at close, 2026-12-08. Authority: owner #1045 7483618747 and 7505422615 ("Defects now, pursuit later"); lead added `quest_to_project`.

1. `kind=ProjectKind.QUEST` in the three builders.
2. `QuestService.close_rewarded`: a live REWARDED record ends `COMPLETED`. `QuestPatch.apply` calls it and clears the current project if it was that record.
3. Bible 04, divergence 2.264, STRAT-364, quest contract.

Changed during work: the per-update step moved to `QuestService.updated_record` for the code-health gate. Not done: pursuit, other kind strings, checkpoint migration.
