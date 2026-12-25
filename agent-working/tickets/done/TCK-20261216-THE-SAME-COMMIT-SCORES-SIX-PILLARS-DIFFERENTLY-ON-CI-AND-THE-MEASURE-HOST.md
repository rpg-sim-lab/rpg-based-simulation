---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-SAME-COMMIT-SCORES-SIX-PILLARS-DIFFERENTLY-ON-CI-AND-THE-MEASURE-HOST
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-THE-SAME-COMMIT-SCORES-SIX-PILLARS-DIFFERENTLY-ON-CI-AND-THE-MEASURE-HOST

## Title
The same commit scores six pillars differently on CI and the measure host

## Status
DONE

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
No fix and no source change. The two hosts did not disagree: the report was a reading error (evidence in the Completion Summary and the investigation artifact).

## Test Summary
Executed on the measure host, audit_mode: run 1 at main `3bafb548b` (both keys, fresh process each, PYTHONHASHSEED 0 and 1); run 2 at `c6952a0ca` (both keys fresh, and inside one process after the fast keys in anchors order). No pytest: nothing changed to test.

## Files Changed
- this ticket, its stored artifacts and closure records only

## Completion Summary
Closed: the same code gave the same world on both machines. The acceptance "identical scores after the fix" is met without a fix.

- **Today, `3bafb548b`:** urban_political s456 500t and frontier_marches s456 200t here equal nightly run 51602940666 on all 11 pillars (status, score, events), under PYTHONHASHSEED 0 and 1.
- **The reported commit, `c6952a0ca`:** the engine reports printed in CI run 49693718476's own log equal this host on every scored pillar (8 urban, 7 marches). Running the keys inside one process gave the same values as a fresh process.
- **Where the six "CI values" came from:** run 49441319341 at `b18564299`, a day and several merges earlier (COMBAT .0921, PROGRESSION -.0164, SOCIAL 15.508, INFORMATION 2.3699, NARRATIVE .7735; marches INFORMATION 1.7). At `c6952a0ca` both keys fail a data-status change first, so pytest printed no scores, and the older values were carried forward as current.
- **Python:** CI had CPython 3.13.12, the measure host 3.13.7; same results.
- **FACTION (urban s456 500t):** at `3bafb548b` it is no-data on both sides; at `c6952a0ca` both sides scored it C.
- **Note, not checked:** other `ci_value` entries in the 143-reds table may also be first-red values and not `c6952a0ca` values. That ticket is closed.
