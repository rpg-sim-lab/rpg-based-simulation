---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE
phase: open
date: 2026-12-25
tags: []
---

# Plan

1. `LifecycleSystem._death_combat`: an old-age death writes `alive_set` False into the body's pending combat update, nothing else. The health rule of the apply step gives 0 HP; the existing alive-to-dead step makes the one corpse.
2. Death ledger: the health old age takes is booked under `HpLossSource.OLD_AGE`.
3. `LAW-DEAD-BODY-READS-ALIVE` drops its OLD_AGE exclusion.
4. Docs: ch01, ch02, limits, hard-law and API contract text. Divergence 2.256 and the parity ledger wait for the milestone.

Built on the heal branch (losses settle before heals); it lands first.
