---
status: historical
layer: simulation
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261227-A-PLACED-BODY-CARRIES-ITS-ARCHETYPES-NEED-AND-DRIVE-PROFILE
date: 2026-12-27
tags: [simulation-quality]
---

# investigation

Written at close, from the work done; no separate investigation was made before the code.

- Born and spawned bodies carried need_profile_id and drive_profile_id; bodies placed by a world carried neither, so caution_safety read 0 for them.
- Label-only populations resolve no row on the body, so the ids had to be set in resolution and written by both build paths.
- The committed compile_context.json of 14 worlds is read by the classic build, so it had to be regenerated.
- The pressure set in pressure_resolver was read only by the target tie's distance factor in tactical.py.
