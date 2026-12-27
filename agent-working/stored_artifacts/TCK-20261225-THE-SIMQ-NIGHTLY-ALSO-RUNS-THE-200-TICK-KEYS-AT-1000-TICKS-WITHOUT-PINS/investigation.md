---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-THE-SIMQ-NIGHTLY-ALSO-RUNS-THE-200-TICK-KEYS-AT-1000-TICKS-WITHOUT-PINS
date: 2026-12-25
tags: [testing]
---

# Investigation
`compare` walks anchored keys only, but `failures` holds every key's failed run, so an unpinned failure would have made the night red. A key anchored
later would also have found an unpinned row as its baseline. `inject_move` took the first scored row, which could be an unpinned one. The rows file's
only reader is the baseline lookup of this tool. Nightly 51602940666: four shards of 3 to 6 minutes; the shard limit is 90 minutes.
