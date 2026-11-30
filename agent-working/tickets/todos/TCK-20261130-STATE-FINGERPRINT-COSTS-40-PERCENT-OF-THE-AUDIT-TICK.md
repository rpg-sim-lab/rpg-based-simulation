---
status: active
layer: performance
authority: P2
audience: agent
ticket_id: TCK-20261130-STATE-FINGERPRINT-COSTS-40-PERCENT-OF-THE-AUDIT-TICK
phase: open
date: 2026-11-30
tags: [performance]
---

# TCK-20261130-STATE-FINGERPRINT-COSTS-40-PERCENT-OF-THE-AUDIT-TICK

## Title
StateFingerprinter.get_fingerprint runs 4 times per audit tick and takes about 40% of it; make it cheaper with byte-identical output

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30, HELD outside M1 (owner #715 7275439822: "Only C3 (Recommended)" passed on as a finding, no dispatch; owner's perf rule: measure now, optimise behind overlapping M1 work). Not dispatched. Hold confirmed on 2026-11-30 (owner, #715 7277753834 and 7277785508: steps B, C and D, so C3 too, are on hold; "don't optimize the rpg or core engine logic now").

Measured (ubuntu lead, executed there, #715 7275368054; PROVISIONAL: 6cfa69591 only, audit mode only, loaded host, one sampled and one unsampled run per world): mean tick 64.24 ms (frontier s42) and 39.10 ms (crowded s46). State fingerprinting 41.8% and 38.6% of the tick: the audit-only stability guard (3 calls) 31.4 / 28.3%, the replay REFINED_UPDATE record (1 call) 10.4 / 10.3%. `_strategic_identity` is the biggest part (25.9% and 20.8% of the tick), `_blocker_ident` within it 14.9% and 11.9%. Upper bound of a saving: 26.8 ms of 64.24 and 15.1 ms of 39.10. That is a ceiling, not a prediction.

TCK-20260914-STATE-FINGERPRINT-COST-OBSERVED (done) read about 1% of the tick with replay on. The two aren't reconciled here: the new profile is audit mode (the stability guard plus the replay record), and the old measure's mode wasn't re-read; compare them when the ticket starts.

Overlap scan: search_docs (fingerprint cost, replay digest cadence) and the todos: the done tickets TCK-20260914-STATE-FINGERPRINT-COST-OBSERVED, TCK-20261003-PERF-HASH-CALLSITE-INVENTORY and TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE; nothing open.

## Scope
1. Make `get_fingerprint` cheaper with BYTE-IDENTICAL output, shown by a test that compares every identity string on a corpus of states with the old and new code (kept as a reference function in the test only).
2. Start from `_strategic_identity` and `_blocker_ident`. No retained state: a cache would be new durable state under the Durable State Rule, so it needs its own typed model or it's out of scope.
3. Report before and after by the same method as the profile, same worlds, loaded-host caveat stated.

## Out of Scope
- Changing when or how often the fingerprint is taken (C1, C2 need the owner), or what it covers.
- C4 and C5 (they could change outcomes; not approved).

## Acceptance Criteria
- Byte-identical output test green on gate-world states and unit fixtures; a measured reduction with its method and limits; no hash moves.

## Related Tickets
- TCK-20260914-STATE-FINGERPRINT-COST-OBSERVED, TCK-20261003-PERF-HASH-CALLSITE-INVENTORY, TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE, TCK-20261130-FRONTIER-PER-BODY-TICK-COST-IS-18-PERCENT-HIGHER-AFTER-PERC-02B

## Related Docs
- docs/performance/tick_cost_growth.md, docs/engine/performance_contract.md

## Related Stored Artifacts
- The profile result is on ubuntu (/data/vboxuser/perf_runs/obs_hc_prof4_result.md, d27db0b8), cited by the record; not read by rpg-planner.

## Related Code Areas
- src/replay/fingerprint.py (get_fingerprint :59, _strategic_identity :181, _blocker_ident :23), src/engine/kernel.py (the call sites)

## Assumptions / Open Questions
- Who does it (perf or rpg) is the lead's; it's rpg-owned code. The profile isn't re-measured by rpg.

## Durable state, lifecycle and clocks
- No new state allowed in this ticket.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
