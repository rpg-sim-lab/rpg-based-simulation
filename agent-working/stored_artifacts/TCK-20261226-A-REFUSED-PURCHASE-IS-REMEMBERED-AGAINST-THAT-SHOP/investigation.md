---
status: active
layer: world
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261226-A-REFUSED-PURCHASE-IS-REMEMBERED-AGAINST-THAT-SHOP
date: 2027-01-01
tags: []
---

# Investigation

Read on main 14ed16c06. Buying is done by the gear errand only (`src/engine/gear_offer.py`). A refused buy ends that errand with its typed reason, and the record of the ended errand keeps the next one from the same shop. Selling and working at the shop ask their own refusals.
