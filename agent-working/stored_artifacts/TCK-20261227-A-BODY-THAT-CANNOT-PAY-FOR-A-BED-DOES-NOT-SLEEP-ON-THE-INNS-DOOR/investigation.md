---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR
artifact_type: investigation
date: 2026-12-27
tags: []
---

# Investigation

Written from the ticket's trace of batch 52007441323.

Found from the daily batch 52007441323 (main 1e02979e1) against 51892200015 (0ae0b5e41), after the lead reported that collapses (5,654 -> 12,031) and refused rests (2,946 -> 6,938) doubled.

Measured from the review records:
- An inn is used from its four orthogonal tiles. In hero_guild_routing (both seeds) and resource_dense_basin s42 all four are held 97-100% of the time from tick 2400 to the end; sandbox_world is held 48-98%. The older batch had 0-83% there.
- 85-96% of the time the holder has less than the 10 coin a bed costs. On average 2 to 6 other bodies wait within 6 tiles with a hunger or sleep goal and enough coin for it. Example: hero_guild_routing s42, body 12 has 225 coin and keeps a hunger goal beside the inn from about tick 4200 to the end.
- People were lodged in the inn 1.8% (s42) and 3.4% (s43) of their time, against 11.6% and 7.9% in the older batch. The beds were not what ran out.
- Sleep goals that end within 12 ticks happen almost only on a door tile (4,227 at a door, 73 elsewhere, in 14 runs). Per 10,000 body-ticks they rose in 13 of 14 runs, for example 13.8 -> 31.2 and 18.9 -> 52.2.

Cause of the loop, from the code and one followed body (hero_guild_routing s42, body 8, on tile (40,32) from tick 3456 on): with no bed it can pay for, the sleep goal's target is `rest_here`, the tile the body stands on, described as "always open". The first execution of a REST in reach of a building with beds is refused when that building has no bed for the body, and "cannot pay" counts as no bed. The sleep goal ends way-closed, the body has no goal, and the next choice is `rest_here` on the same tile. It repeats until the body collapses on the door.

Not proven: why the loop became more common. It existed before. More townspeople alive (202 -> 351) and beds chosen from memory (#1407) are both candidates.
