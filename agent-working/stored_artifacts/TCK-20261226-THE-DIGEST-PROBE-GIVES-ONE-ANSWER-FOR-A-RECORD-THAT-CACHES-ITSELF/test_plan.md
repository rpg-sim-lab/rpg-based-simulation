---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-DIGEST-PROBE-GIVES-ONE-ANSWER-FOR-A-RECORD-THAT-CACHES-ITSELF
artifact_type: test_plan
date: 2026-12-26
tags: [testing, determinism]
---

# Test plan

In `tests/architecture/test_state_digest_probe_perturb.py`:
1. Parametrized over a memo that is the record itself, None, and another record: the path `state.items[]._readonly_cache` is reported once, as `unhashed`, with a hasher that does not read the memo.
2. No path below the memo (`..._readonly_cache.<field>`) is reported.
3. After the probe the memo holds the same object as before.

Then the whole check: `tests/architecture/test_state_digest_covers_every_field.py`. Both files run in one queued job.
