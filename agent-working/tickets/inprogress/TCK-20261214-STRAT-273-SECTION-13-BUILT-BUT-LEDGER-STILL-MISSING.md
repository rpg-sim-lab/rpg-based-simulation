---
status: active
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261214-STRAT-273-SECTION-13-BUILT-BUT-LEDGER-STILL-MISSING
phase: open
date: 2026-12-14
tags: [combat]
---

# TCK-20261214-STRAT-273-SECTION-13-BUILT-BUT-LEDGER-STILL-MISSING

## Title
Parity entry STRAT-273 and Bible ch04 §13 still say perceived power is "missing" and "not yet implemented", though #190 built it on 2026-09-14

## Status
INPROGRESS

## Tier
hotfix

## Type
repair

## Priority
P2

## Route
R0

## Estimate
files 3; src 0; layers 0

## Request Summary
rpg-planner open item (handover 12-14): re-assess STRAT-273. A read-only audit (mechanics-auditor, against origin/main 739952240) plus a planner spot-check found that TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER (1e075b807, #190) built §13.2, §13.3, §13.6 and the witness scan of §13.7. It also turned ENABLE_COMBAT_ENGAGEMENT on by default. Its scope said "STRAT-273 ... update to verified on completion", but the entry stayed `missing`, and §13 still says "declared, not yet implemented" and "default OFF".

## Scope
1. STRAT-273: `verified` for §13.2, §13.3 and §13.6, with v2_evidence, test_path and support_boundary.
2. New STRAT-373 (`missing`, P2): §13.7's "better than passive observation". The witness gets a plain passive estimate plus noise; only salience is raised.
3. Ch04 §13: correct the status line, the flag paragraph, the §13.3 flat-threshold and dead-`intel` passages, §13.9's noise sentence, §13.10 and the Source line, and add a §13.7 limit line citing this ticket.
4. File follow-up TCK-20261214-A-WITNESS-LEARNS-NOTHING-FROM-THE-FIGHT-IT-SAW, held until after M1.

## Out of Scope
Any src or test change. Building §13.7's learning half (the follow-up). The 339 schema errors in strategic_cognition.yaml, which are already on main.

## Acceptance Criteria
1. STRAT-273 is verified, with real code and test paths that exist.
2. STRAT-373 records the witness gap, with the follow-up ticket id.
3. §13 no longer says unbuilt for anything built, and names the one limit.
4. My entries add no new schema errors.
5. The cited tests pass in a host gap (planner run with its own GO).

## Related Tickets
TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER; TCK-20260913-NO-MECHANISM-RECORDS-PER-ENEMY-KIND-DANGER; TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS (STRAT-372); TCK-20261214-A-WITNESS-LEARNS-NOTHING-FROM-THE-FIGHT-IT-SAW.

## Related Docs
docs/mechanics/04_strategic_cognition.md §13; docs/parity_ledger/strategic_cognition.yaml.

## Related Stored Artifacts
None.

## Related Code Areas
src/domains/combat_engagement/{power,perception,memory_store,phase}.py; src/domains/optimization/feature_flags.py.

## Assumptions / Open Questions
STRAT-373 is `missing`, not a divergence. Accepting the witness gap as intended would be a design call for the owner, and is not made here.

## Durable state, lifecycle and clocks
None: docs and ledger only.

## Problem
The ledger and Bible said a built, default-on mechanism did not exist. That hid the one real gap (a witness learns nothing from the fight).

## Approach
Correct the ledger and Bible from a code and test read. Record the gap as its own entry with a follow-up.

## Revert Path
Revert the commit; docs only.

## Implementation Notes
The audit was a read only; the tests were not run in it because the host was busy (check_v4). The support_boundary says so.

## Test Summary
Pending: test_power.py, test_phase4_opponent_perception.py, test_memory_store.py, test_witnessed_combat.py in the next host gap.

## Files Changed
docs/parity_ledger/strategic_cognition.yaml; docs/mechanics/04_strategic_cognition.md; this ticket; the follow-up ticket.

## Completion Summary
Pending the test run.
