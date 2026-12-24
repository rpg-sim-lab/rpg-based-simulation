---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING
artifact_type: test_plan
tags: []
---

# Test plan

- Construction refuses: a guild pair on a tie, a too short engagement hold, a rejected field, an unreadable or missing items file.
- The warmup refuses an unreadable file of every registered family, by name.
- After a refusal every consumer holds what it held before, and no thread was started.
- Control: the shipped content builds a kernel that ticks, with main's hashes.
