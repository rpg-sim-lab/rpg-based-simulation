---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-DIGEST-PROBE-GIVES-ONE-ANSWER-FOR-A-RECORD-THAT-CACHES-ITSELF
artifact_type: investigation
date: 2026-12-26
tags: [testing, determinism]
---

# Investigation

The cause is in the ticket under Problem, read on main by testing-planner before any code. The one reader of a node memo is `deep_freeze`, which returns the same record when the memo is None, so the memo cannot change a decision.
