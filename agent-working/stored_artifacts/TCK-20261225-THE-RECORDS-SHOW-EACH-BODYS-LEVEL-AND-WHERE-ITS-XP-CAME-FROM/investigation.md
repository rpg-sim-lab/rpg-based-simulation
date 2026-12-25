---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-RECORDS-SHOW-EACH-BODYS-LEVEL-AND-WHERE-ITS-XP-CAME-FROM
artifact_type: investigation
tags: []
---

# Investigation

- ResourceTransactionSystem.resolve_all clears resource_transfers after resolving them, so XpGrant never reaches the recorder.
- EvolutionSystem consumes reward.xp_gain and applies the rested multiplier once to a body's sum of the tick.
- Both XP carriers (xp_reward, reward_upd.xp_gain) pass through the resolver's one merge helper.
