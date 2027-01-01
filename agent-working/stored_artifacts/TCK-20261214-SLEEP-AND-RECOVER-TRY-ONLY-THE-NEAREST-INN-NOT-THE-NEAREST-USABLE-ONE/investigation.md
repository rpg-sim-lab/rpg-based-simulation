---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261214-SLEEP-AND-RECOVER-TRY-ONLY-THE-NEAREST-INN-NOT-THE-NEAREST-USABLE-ONE
date: 2027-01-01
tags: []
---

# Investigation

Read on the batch branch (main 65e604d7e merged in). `SleepScorer` and `RecoverScorer` both choose through the reader of known places, which drops the places a body cannot use before it takes the nearest. The fallback, resting where the body stands, is unchanged.
