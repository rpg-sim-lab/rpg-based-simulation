---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-SIMQ-ROUTING-SEED42-1000T-COGNITION-GRADE-UNOWNED
phase: done
date: 2026-12-02
tags: [regression]
---

# TCK-20261202-SLOW-SIMQ-ROUTING-SEED42-1000T-COGNITION-GRADE-UNOWNED

## Title
simq_routing_test seed42 1000t COGNITION grade-stability test fails on main and has no owner

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-12-02, report-only, under the owner's answer on the slow-suite reds (#715 7307994271: "rpg-planner triages, after #1044"; context 7307622443). One ticket per UNOWNED slow red; cause unknown. The slow suite stays non-blocking.

- Test: `tests.unit.worldassembly.test_corpus_diversity::test_simq_routing_test_seed42_1000t_cognition_grade_stability`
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

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Red in 12 of 12 runs. The message on 12-04 is "COGNITION: pillar gained data (anchor is no-data, live='A'): re-anchor under a ruling". This is the same class as the 500t sibling and urban s123 500t. Disposition: one rpg ruling (is the new COGNITION data intended, after #996?) covers all three. If it is intended, testing re-anchors through tools/test_architecture/simq_reanchor.py under that ruling (never by hand). If it is not, it is an rpg bug.

Owner ruling 2026-12-05 (folded in by testing-planner; #1045 7436251301, 7436468808, 7436473131, verified by API; ticket text only, no code or entry changed here). 7436251301 item 3: known red plus a bug ticket, with no re-anchor now. The red gets a known-red entry with an expiry, owned by a scorer-defect ticket. That ticket covers per-episode gating, one shared meaning for the emitter and the scorer, a re-run and then a re-anchor, and it notes the double score() call. The behaviour half goes to the held cognition rework. 7436468808 item 1: the pin `..._has_no_owner_for_a_corpus_anchor_after_the_baseline_v1_reanchor` exempts `simq_routing_test_seed42_1000t_cognition`, with a comment citing both comments in the UP42 form. Item 2: the pin `..._owns_the_one_corpus_test_that_reads_a_held_row_by_its_exact_id` asserts that s42 500t and 1000t are owned `broken` under TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK. Item 3: the expiry is 2026-12-31. This ticket closes when that entry lands.

## Test Summary
Nothing was run. The failing values are from the Slow regression check-run annotations of run 47387037946 (schedule, 9a6e2e5d3, 2026-12-04).

## Files Changed
None in this ticket. The known entry landed in #1067 (93751879e): tools/test_architecture/slow_known_reds.yaml.

## Completion Summary
Closed 2026-12-05 by testing-planner with no code change. This ticket asked for an owner for an unowned slow red. Owner answer #1045 7436251301 gave the route, and #1067 (93751879e) landed the scoped known entry: kind broken, owner rpg-planner, ticket TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK, expiring 2026-12-31. The entry's owning ticket then moved: #1072 (096cd7414) re-owned it to TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS (owner #1045 7441663650; named by rpg-planner 7441625200), expiry unchanged; on main 096cd7414 that is the entry's ticket. The red is now owned, so this ticket's ask is met. Run 47387037946: `simq_routing_test_seed42_1000t COGNITION: pillar gained data (anchor is no-data, live='A'): re-anchor under a ruling`, with event_count 77, raw_score 385.0, normalized_score 1.218, grade A and loop_detected True. The pin exemption for this row also landed in #1067. The cause stays with TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS; this close does not fix or re-anchor anything. If the entry expires on 2026-12-31 without a fix, the red shows as EXPIRED, and that is the owning ticket's to handle, not a reopen of this one. The failing value above is from run 47387037946, before #1072 changed the COGNITION scorer; the 12-05 scheduled run 47574263894 on 096cd7414 reads the post-fix grade C, still owned (#1045 7451847335).
