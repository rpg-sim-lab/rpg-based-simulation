---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-DIGEST-PROBE-GIVES-ONE-ANSWER-FOR-A-RECORD-THAT-CACHES-ITSELF
artifact_type: plan
date: 2026-12-26
tags: [testing, determinism]
---

# Plan

Change only the three files named in the ticket.

1. `tests/architecture/state_digest_probe.py`: add the constant `READONLY_FIELD = "_readonly_cache"`. In `probe_state.visit`, handle a field of that name before the `_is_instance(value)` branch: do not visit the value and do not call `_recurse_existing`. When the value is not None, the changed value is None with nothing inserted; when it is None, use `perturb(value, hint)` as today. The rest (set, digest, status, restore) stays the shared path below, so write it as a choice of `new, inserted`, not as a second copy of the block. Say in the module docstring, in one sentence, why: whether the memo is set depends on when the record was last copied.
2. `tests/architecture/test_state_digest_probe_perturb.py`: tests as in `test_plan.md`, in the style of the tests there (small dataclasses, `_ReprHasher` replaced where a repr would recurse).
3. `tests/architecture/state_digest_allowlist.yaml`: under the pattern `derived caches`, in alphabetical order, add one `matched` item for each path the check reports as new. For resource nodes the site is: `points to the record itself: src/core/state.py:<line of ResourceNodeState.__post_init__>; None after apply.replace (src/engine/apply.py:<line>), and then deep_freeze returns the same record (src/core/immutability.py:<line>)`, with the real line numbers. If `state.ground_items[]._readonly_cache` is reported, add `|\.ground_items\[\]` to the pattern's regex and give it the same kind of site from `src/core/models/world_records.py`.

Stop and report when the check names a path that does not end in `_readonly_cache`, or calls any existing row stale.
