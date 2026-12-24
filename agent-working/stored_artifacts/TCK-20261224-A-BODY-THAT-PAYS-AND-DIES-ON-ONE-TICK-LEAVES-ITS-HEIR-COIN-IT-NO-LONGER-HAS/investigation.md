---
status: historical
layer: economy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS
phase: done
date: 2026-12-24
tags: []
---

# Investigation

- The lifecycle phase runs after the resource phase, so the body's pending update already holds every payment, sale, meal, wage and harvest of the tick. The estate and the resolver's check both read the inventory from the start of the tick instead.
- Goods had the same fault as coin: an item sold or eaten on the death tick also reached the heir.
- Coin and goods gained on the death tick stayed with the dead body. Nothing was lost, but the heir missed them.
- Nothing after the resource phase writes a body's inventory except the settling of the estate itself. The capacity phase touches strategic records only.
- A body cannot be looted on the tick it dies: its corpse is built when the tick is applied, after the heir took the estate.
- A body that dies of old age leaves no corpse today; its goods stay on its record (TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE).
