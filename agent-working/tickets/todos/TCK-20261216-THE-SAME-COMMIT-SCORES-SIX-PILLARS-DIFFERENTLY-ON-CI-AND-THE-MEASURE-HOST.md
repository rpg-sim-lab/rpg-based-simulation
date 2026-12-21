---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-SAME-COMMIT-SCORES-SIX-PILLARS-DIFFERENTLY-ON-CI-AND-THE-MEASURE-HOST
phase: open
date: 2026-12-16
tags: []
---

# TCK-20261216-THE-SAME-COMMIT-SCORES-SIX-PILLARS-DIFFERENTLY-ON-CI-AND-THE-MEASURE-HOST

## Title
The same commit scores six pillars differently on CI and the measure host

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 3; src 0-40; layers 1

## Request Summary
Found by lane B's classification of the 143 band reds (TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS, investigation.md section 5, observed, not traced). Two runs at commit c6952a0ca were compared: the sealed re-anchor root's unoffset (k0) runs, on the ubuntu measure host, and CI run 49693718476. 89 score rows agree to full precision. Six do not:
- urban_political s456 500t: COMBAT, PROGRESSION (.080 vs -.016), SOCIAL, INFORMATION and NARRATIVE;
- frontier_marches s456 200t: INFORMATION (1.0 vs 1.7).

Each host repeats its own value: CI gives the same value on every later push. So the run is deterministic per host but not across hosts. An anchor measured on one host may then fail on the other. Determinism is a hard rule.

## Scope
1. Find the first point where the two runs diverge on these two keys. Re-run one key on the measure host (one host-queue kit, audit_mode, the same command CI uses) and compare its event stream with a CI artifact of the same key, or with a CI rerun that uploads the stream.
2. Name the cause: environment (PYTHONHASHSEED, locale, library or Python version, CPU count or worker scheduling, float or ordering differences), or code (an unseeded draw, iteration over a set or dict whose order depends on hashing, time-dependent behaviour).
3. Fix it if it is in src, with a test that pins the order. If it is environment-only, make the kits and CI pin the same environment, and record that in the SimQ docs.

## Out of Scope
- Re-anchoring. The affected anchors are re-measured in the after-M1 re-anchor of the 143, once this is fixed.

## Acceptance Criteria
- The first divergent event and its cause are named, with evidence labelled executed.
- After the fix, both keys give identical scores on CI and the measure host at the same commit.
- After the fix, recheck urban_political_seed456_500t FACTION. It was re-anchored by the ONE re-anchor (3f23ec91b) to C -0.0832 from runs on the measure host, and it was not in the compared set.

## Related Tickets
- TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-PRE-EXISTING-REDS-THAT-MAIN-NEVER-RUNS
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS

## Related Docs
- docs/simulation_quality/
- docs/engine/kernel.md (determinism)

## Related Stored Artifacts
- The 143-reds ticket's table.tsv and investigation.md section 5.

## Related Code Areas
- tools/calibrate_simq.py (audit_mode run path)
- src/simulation_quality/

## Assumptions / Open Questions
- The sealed root (and so k0) was run on the ubuntu host, and CI on GitHub runners. Which Python and library versions each used is not yet compared.

## Durable state, lifecycle and clocks
N/A for the investigation. If the cause is an ordering defect in src, the fix must keep the authoritative apply order deterministic, and a test must pin it.

## Problem
The same commit gives different pillar scores on two hosts for two keys. Anchors are therefore host-dependent.

## Approach
Find the first divergent event between the two hosts' runs, name its cause, and fix it in code or pin the environment.

## Revert Path
One commit, if src changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
