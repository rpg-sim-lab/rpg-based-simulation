---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED
phase: inprogress
date: 2026-12-02
tags: [regression]
---

# TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED

## Title
urban_political seed42 1000t SOCIAL grade-stability test fails on main and has no owner

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-12-02, report-only, under the owner's answer on the slow-suite reds (#715 7307994271: "rpg-planner triages, after #1044"; context 7307622443). One ticket per UNOWNED slow red; cause unknown. The slow suite stays non-blocking.

- Test: `tests.unit.worldassembly.test_corpus_diversity::test_urban_political_seed42_1000t_social_grade_stability`
- first failing run 45507197194 at 0a4fbfd55 (2026-11-24, workflow_dispatch); last passing tested run before it 45396766966 at 4f2f284cb. Commits between: #1013 (replay digest cheaper, byte-identical), #1014 (replay wall-clock timer), #996 (a subject remembers why a place failed; a crowded place is a wait).
- Still failing at 86cf9178 (scheduled run 46579968287, #390). Logs are 403 from this host, so the failing value is not read here.
- These corpus grade-stability tests come and go between runs (#390: NEW and FIXED lists, 11-24 to 11-30), and four others in the family fail and pass on the same sha (the slow_known_reds notes). So a single first-failing run doesn't establish a cause.

## Scope
1. Read the failing assertion (value vs anchor or expectation) from the run's JUnit, through a seat that can read the artifact, or from one local run under its own S9 and a host slot.
2. Bisect only if the read leaves the first mover open; each run gets its own S9.
3. Then either a fix ticket, or an owner question (a re-anchor or expectation change is an owner ask with a file sha), or a scoped known entry with this ticket as owner, if the owner accepts one.

## Out of Scope
- Changing the test, its anchor or a known entry without the owner.

## Acceptance Criteria
- The failing value is read and recorded, and the test ends in one of the three outcomes in Scope 3.

## Related Tickets
- TCK-20260822-STANDARD-SLOW-REGRESSION-CI-JOB-EXIT-CODE-2 (the obsolete owner of the family's other entries)
- TCK-20261123-FOUR-CORPUS-GRADE-STABILITY-GUARDS-PASS-AND-FAIL-ON-THE-SAME-SHA-GET-FLAKY-ENTRIES (the four same-sha flaky guards of the family, owner ruling #715 7090968271)
- overlap scan: #390 and slow_known_reds.yaml; no entry or open ticket owns this test.

## Related Docs
- docs/testing (slow regression), #390

## Related Stored Artifacts
- Slow runs 46579968287, 46413614952, 45507197194 (GitHub Actions)

## Related Code Areas
- tests/unit/worldassembly/test_corpus_diversity.py, tests/integration/scenarios/test_demographics.py

## Assumptions / Open Questions
- Whether the test is deterministic on one sha; the family's notes say some are not.

## Durable state, lifecycle and clocks
- None: triage.

## Problem
A slow test fails on main with no owner, so the slow run is red with nobody tracing it.

## Approach
Read the failing value, then decide between a fix, an owner question and a scoped known entry.

## Revert Path
No code.

## Implementation Notes
- 2026-12-04, rpg-implementer-ubuntu-2, branch `rpg-ubuntu-social-score-breakdown` from origin/main 183db2e9c. Dispatch: rpg-planner-ubuntu under owner #1045 7417082241 item (2), FIRST STEP ONLY (owner 7410894649 B5): a per-rule SOCIAL score breakdown for urban_political s42 1000t, arm A 6021160c4 (main before #1061 fight XP) vs arm B 183db2e9c. Investigation only: no src/test/anchor/known-entry change. rpg-designer-ubuntu pairs on the read. Plan: staging plan.md. No run without lead's S9 GO on #1045.

- 2026-12-04, step 1 done (no close: step 1 only). Kit 07cc069b5 + the checker fix 99e83cfb6 (kit_preflight (f) `names_a_script`). Runs: R0 VOID (seal 470bb1fc, a check-(f) false positive on `paired\.py`); R0b OK (seal 5bb18f54); R1 OK (GO #1045 7418012548, seal ef73c43c). Both recorded values were reproduced exactly (A 42.108, B 31.599).
- Joint reading (with rpg-designer-ubuntu, sent to rpg-planner-ubuntu): the SOCIAL drop is the normaliser, not a social loss. Both arms grade S, and only the numeric comparison with the anchor 51.887 fails. B earns +7.7% raw (31599 vs 29349) and runs to t1000 (D 1000). A's activity ends at t697 (D 697). By design (TCK-20260702-SIMQ-UPLIFT-GRADE-DECAY), D ignores silence after a pillar's last event, so A's early stop raises its value (29.349 over the whole run). Whether SOCIAL needs another denominator is the SimQ owner's question. No anchor or test change proposed.
  (a) B is behind t200-t499 and ahead from t500. (b) The only negatives are expired offers, A -171 / B -158; the one-shot penalties and broken contracts are 0 in both. (c) One seed, one run per arm.
- Mechanism of A's stop: `phase.py:133` evaluates only entities with help needs, a group or an incoming offer. A's open contracts reach 0 by t699, with the last offer at t598 and the last completion and cooperation at t697. "Help needs empty" is inferred. Why A stops offering after t598 is open; a step 2 needs its own owner route and GO.
- SOLO finding (mine; the designer confirmed it): 78% of cooperation events are SOLO decisions, each scored +4 as "help accepted". It is the same share in both arms, so it doesn't explain the drop. For the SimQ owner.
- Detail and evidence sha256s: staging investigation.md sections 6-7.

- 2026-12-04, found cause (SimQ owner's view relayed by lead-planner from u24 rpg-planner, on #1045 issuecomment-7418151258; the owner stopped this ticket at step 1, #1045 7418182863): the red is a scorer defect, not a social regression. (1) The SOCIAL normaliser divides by the span to the last SOCIAL event, so the pre-#1061 run, whose contract chain stops at t697, is scored over 697 ticks (42.108) while the #1061 run, active to t1000 with more raw points (31599 vs 29349), is scored over 1000 (31.599). (2) The scorer pays +4 cooperation_active to every cooperation_event, 77-78% of which are SOLO decisions, in both arms alike. The fix is filed as TCK-20261204-SIMQ-NORMALISER-REWARDS-A-PILLAR-THAT-GOES-QUIET-AND-SOCIAL-PAYS-SOLO-AS-COOPERATION (post-M1, with a measured re-anchor owner ask). This ticket stays open and keeps the #1062 known entry until that lands; if 2026-12-31 comes first, u24 asks the owner for a re-date.

## Test Summary

## Files Changed

## Completion Summary
