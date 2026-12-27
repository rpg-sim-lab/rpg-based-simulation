---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-THE-SIMQ-NIGHTLY-GOES-RED-ONLY-FOR-A-DRAMATIC-CHANGE-OR-A-FAILED-RUN
date: 2026-12-25
tags: [testing]
---

# Investigation
`compare` set `red` from new moves, status flips and failures. The rolling issue's tracked set held every out-of-pins pillar, so it followed moves; the
shared core closes the issue when the set is empty. The demo moved one row, which the new rule cannot see.
