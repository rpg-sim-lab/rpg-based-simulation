---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT
artifact_type: test_plan
tags: []
---

# Test plan: quest record defects

Written at close, 2026-12-08. The tests were written with the code, before any run.

tests/unit/quest/test_guild_quest_record.py: typed kind from each of the three builders; REWARDED ends COMPLETED and frees the slot; COMPLETED and REWARD_PENDING stay live; an ABANDONED record is untouched; a closed current project is cleared and another current one is kept; determinism; the status sequence; checkpoint round-trip with the same canonical hash.

Scope run: see the ticket's Test Summary.
