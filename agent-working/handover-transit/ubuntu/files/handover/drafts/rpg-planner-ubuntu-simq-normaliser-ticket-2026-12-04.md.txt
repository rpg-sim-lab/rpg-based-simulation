# Draft by rpg-planner-ubuntu, 2026-12-04, for rpg-implementer-ubuntu-2 to commit on rpg-ubuntu-social-score-breakdown (single writer)

Two pieces. PART 1 = a new ticket file at agent-working/tickets/todos/TCK-20261204-SIMQ-NORMALISER-REWARDS-A-PILLAR-THAT-GOES-QUIET-AND-SOCIAL-PAYS-SOLO-AS-COOPERATION.md (content between the PART 1 markers, verbatim). PART 2 = a cause note appended to the Implementation Notes of TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED (verbatim).

===== PART 1 BEGIN =====
---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261204-SIMQ-NORMALISER-REWARDS-A-PILLAR-THAT-GOES-QUIET-AND-SOCIAL-PAYS-SOLO-AS-COOPERATION
phase: open
date: 2026-12-04
tags: [simulation-quality, calibration]
---

# TCK-20261204-SIMQ-NORMALISER-REWARDS-A-PILLAR-THAT-GOES-QUIET-AND-SOCIAL-PAYS-SOLO-AS-COOPERATION

## Title
SimQ's normaliser rewards a society that goes quiet, and SOCIAL pays a SOLO or DEFER decision as cooperation

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner-ubuntu on 2026-12-04 as a filing only (no implementation), on the SimQ owner's view (u24 rpg-planner, relayed by lead-planner-u24 and lead-planner, on the reading at #1045 issuecomment-7418151258). Post-M1: SimQ drift is deferred in M1.

Found by the SOCIAL per-rule breakdown of TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED (urban_political seed 42, 1000 ticks, audit mode; run R1 under #1045 GO 7418012548, seal ef73c43c; arms 6021160c4 before #1061 and 183db2e9c after it):
- Before #1061 the run earns 29349 raw SOCIAL points and its last SOCIAL event is at t697, so the denominator is 697 and normalized_score is 42.108. After #1061 it earns 31599 raw points with events to t1000, so the denominator is 1000 and the score is 31.599. Over the whole run the first arm would be 29.349. In the first arm the bodies stay alive and active to t1000; what stops is the contract chain (last offer t598; open contracts reach 0 by t699, so the cooperation phase skips every entity).
- 78% (A 5056 of 6447) and 77% (B) of cooperation_event rows carry decision SOLO, plus DEFER_NO_PARTNER and other postures; the SOCIAL scorer pays +4 `cooperation_active` to each, under the reason "cooperation event (joint task or help accepted)".

SimQ owner's view (relayed, not an owner decision):
1. The denominator is a scorer defect: normalising by the span to the last event rewards a pillar whose activity stops. The denominator should be the run's simulated length (a fixed horizon).
2. A SOLO decision scores 0 for cooperation. The event itself is right (it records an engagement weighed and declined); the scorer's pay and label are the defect.

## Scope
1. Normaliser: replace `effective_denominator = max(current_tick // 4, last_event_tick)` (src/simulation_quality/quality_report.py, QualityReportBuilder.build) with the run's simulated length (a fixed horizon in simulated ticks) for EVERY pillar. SimQ owner's ruling (relayed by lead-planner, 2026-12-04): going quiet is not SOCIAL-specific, and a SOCIAL-only exception would be a hidden divergence in the scoring law. The formula came from TCK-20260702-SIMQ-UPLIFT-GRADE-DECAY (so early bursts are not diluted); this ticket replaces it. No pillar is exempted in advance: a pillar whose events are legitimately end-loaded or one-off (e.g. WORLD calamities, FACTION) is named with its measured numbers in Scope 4 and asked about then.
2. SOCIAL scorer (src/simulation_quality/scorers/social.py): `cooperation_event` pays by its payload decision. SOLO pays 0; the pay for DEFER_NO_PARTNER, REQUEST_HELP, JOIN_PARTY, HIRE_SUPPORT is set by the SimQ owner before code, and the reason text matches what is paid.
3. Update docs/simulation_quality/quality_scoring_contract.md §4.4 (it states the horizon as simulated ticks for all pillars) and docs/guides/simulation_quality.md "Grade scale" in the same change.
4. Measure the effect on the corpus grade anchors before landing: the move is reported per pillar per test (old and new values), so the one re-anchor ask shows each pillar's shift; any end-loaded or one-off pillar is named there with its numbers. The re-anchor is ONE owner ask with those measured numbers. Nothing is re-anchored without it.

## Out of Scope
- Implementation before an owner go; this ticket is a filing.
- Any change to cooperation behaviour (why a society stops offering contracts: see Related Tickets).
- Re-anchoring outside the measured owner ask.

## Acceptance Criteria
- A run whose pillar activity stops early is not scored higher than the same activity sustained to the end of the run (a test with two event streams that differ only by a quiet tail).
- A SOLO cooperation_event adds 0 to SOCIAL; each posture's pay matches the ruled table (tests per posture).
- urban_political seed 42 1000t: the two arms of R1 rescored under the new rules, reported, and the known entry of TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED resolved by the owner's re-anchor answer.
- Every pillar uses the run's simulated length as its denominator (one test per pillar class, or a parametrised test over all pillars).
- The corpus measurement lists the move per pillar per test.
- Docs updated as in Scope 3.

## Related Tickets
- TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED (found it; owns the #1062 scoped known entry to 2026-12-31)
- TCK-20260702-SIMQ-UPLIFT-GRADE-DECAY (introduced the last-event denominator)
- TCK-20261118-COOPERATION-STOPS-EARLY-IN-URBAN-S123-WHILE-FATIGUE-PILES-UP-AS-THE-CURRENT-PROJECT (a related behaviour finding: cooperation stops early; not this ticket's scope)
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT (other anchor reds a denominator change may move)

## Related Docs
- docs/simulation_quality/quality_scoring_contract.md §4.4 Normalized Score
- docs/guides/simulation_quality.md, Grade scale

## Related Stored Artifacts
- agent-working/staging_artifacts/TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED/ (investigation.md §7, r1_breakdown.md, quiet_read.txt, coop_decision_read.txt)

## Related Code Areas
- src/simulation_quality/quality_report.py (QualityReportBuilder.build)
- src/simulation_quality/scorers/social.py (cooperation_event)
- src/domains/cooperation/phase.py:203-210 and src/observability/event_shapers.py:821-829 (where the decision is written and emitted; unchanged)
- tests/unit/worldassembly/test_corpus_diversity.py and config/simulation_quality grade anchors (re-anchor)

## Assumptions / Open Questions
- Resolved 2026-12-04 (SimQ owner, relayed by lead-planner): the fixed horizon applies to every pillar; nothing exempted in advance (Scope 1, 4).
- Pay per posture other than SOLO? (SimQ owner)
- One seed, one run per arm found it; the corpus measurement in Scope 4 shows how wide it is.

## Durable state, lifecycle and clocks
- None: a scoring change over recorded events; no simulation state. The denominator reads the run's tick count only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
===== PART 1 END =====

===== PART 2 BEGIN =====
- 2026-12-04, found cause (SimQ owner's view relayed by lead-planner from u24 rpg-planner, on #1045 issuecomment-7418151258; the owner stopped this ticket at step 1, #1045 7418182863): the red is a scorer defect, not a social regression. (1) The SOCIAL normaliser divides by the span to the last SOCIAL event, so the pre-#1061 run, whose contract chain stops at t697, is scored over 697 ticks (42.108) while the #1061 run, active to t1000 with more raw points (31599 vs 29349), is scored over 1000 (31.599). (2) The scorer pays +4 cooperation_active to every cooperation_event, 77-78% of which are SOLO decisions, in both arms alike. The fix is filed as TCK-20261204-SIMQ-NORMALISER-REWARDS-A-PILLAR-THAT-GOES-QUIET-AND-SOCIAL-PAYS-SOLO-AS-COOPERATION (post-M1, with a measured re-anchor owner ask). This ticket stays open and keeps the #1062 known entry until that lands; if 2026-12-31 comes first, u24 asks the owner for a re-date.
===== PART 2 END =====
