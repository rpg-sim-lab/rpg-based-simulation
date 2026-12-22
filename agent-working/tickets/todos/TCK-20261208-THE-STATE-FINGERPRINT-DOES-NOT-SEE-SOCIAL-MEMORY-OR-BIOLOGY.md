---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY
phase: open
date: 2026-12-08
tags: []
---

# TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY

## Title
The state fingerprint does not see social memory, bond contents or biology, so the kernel's isolation guard cannot catch a read-phase write to them

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Found by testing's single-trial AC2 positive control (#1045, testing-planner's report on 2026-12-08). The kit at c477e907b ran frontier_living_world for 200 ticks, once with runtime seed 43 and once with 44. The run ids were frontier_living_world_43_200_4146475_c46e2133 and frontier_living_world_44_200_4147252_322260f5, in /mnt/data2/rpg-measure/single-trial-determinism/tree2-db574c48b/data/runs. The two runs gave the SAME `StateFingerprinter.get_fingerprint()["state_hash"]` (c41f8df8…). Yet their SOCIAL raw scores (15299 vs 15303), event counts (4093 vs 4094) and end-state dumps all differ.

Inspected (rpg-planner, src/replay/fingerprint.py:59-155): for each entity, the fingerprint covers identity, position, hp, gold, project and objective ids, readiness, the skill count, the items, `len(social.bonds)`, reputation, regional reputation and the strategic identity. It leaves out:
- social memory and the contents of bonds;
- biology (hunger, sleep debt);
- cognition memory (known places, swept cells).

The class docstring says it catches cases where "group/social/tactical changes are silently ignored". For social state beyond bond counts and reputation, that is not true.

What depends on it: `Kernel._guard_stability` (src/engine/kernel.py:1086-1093) compares `state_hash` before and after a phase to detect an "Isolation Breach". A read-phase write to any omitted field goes unseen. The proof digest (flat-sha256-v3, CanonicalStateHasher) is not affected; it hashes the whole canonical state.

## Scope
- Decide, per omitted field group, whether the fingerprint should cover it. Alternatively, make the guard use a digest that does cover it. Weigh this against the cost: TCK-20261130-STATE-FINGERPRINT-COSTS-40-PERCENT-OF-THE-AUDIT-TICK. Owner 11-30: no engine optimisation now; a cost rise is a flag.
- Cover the occupation too, or list it as not seen: `src/replay/fingerprint.py` hashes the legacy role but not the occupation, which can change during a run since item 8 stage 8a.
- Fix the class docstring so it states what it does and does not see.
- Add a canary test: mutate one omitted field on a copy and assert what the guard sees.

## Out of Scope
- The proof digest (v3) and replay certification.
- The testing kit's control signal (testing's own kit fix).

## Acceptance Criteria
- Each field group is either covered by the guard's hash or listed as "not seen" in the docstring and the observability docs.
- The canary test passes.
- The tick-cost change is measured and reported.

## Related Tickets
- TCK-20261130-STATE-FINGERPRINT-COSTS-40-PERCENT-OF-THE-AUDIT-TICK
- TCK-20260902-SOCIAL-CANONICAL-HASH-GAP (the canonical-hash side, done)

## Related Docs
- docs/plans/architecture/conformance_suite_design.md §4.1a (the fingerprint's known blind fields)
- docs/engine/deterministic_execution.md

## Related Stored Artifacts
- The testing AC2 evidence pair above (tree2-db574c48b, pending its owner delete ask).

## Related Code Areas
src/replay/fingerprint.py, src/engine/kernel.py (_guard_stability), src/core/state.py (fingerprint)

## Assumptions / Open Questions
- Second data point (testing, AC2 v2 on kit 23ead9a60, 2026-12-09): k1 vs k2 again had the SAME state_hash while the pillar vector and the canon dump differed. Run ids: /mnt/data2/rpg-measure/single-trial-determinism/ac2_v2_out/run_ids.txt.
- Inspected only; no run of mine. Frozen dataclasses make a read-phase write unlikely, so the guard is a backstop, hence P3.

## Durable state, lifecycle and clocks
None new.

## Problem
The isolation guard's hash omits social memory, bond contents, biology and cognition memory, so a read-phase write to them passes the guard.

## Approach
Choose the covered field set against the measured cost; fix the docstring; add the canary test.

## Revert Path
git revert.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
