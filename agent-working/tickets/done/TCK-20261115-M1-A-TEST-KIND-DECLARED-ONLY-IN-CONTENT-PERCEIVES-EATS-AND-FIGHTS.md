---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS
phase: done
date: 2026-11-15
tags: [testing]
---

# TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS

## Title
Milestone 1's content-alone probe: a test kind declared only in test content, with no code change, perceives, eats and fights by its declarations through the real kernel

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Split on 2026-11-15 from TCK-20261109-M1-NO-NAME-CHECKS-PROBE-AND-CONTENT-ALONE-KIND-PROBE (its scope item 2). That ticket was filed by rpg-planner on 2026-11-09 under the milestone 1 epic (owner #715 6731822583). The owner gave it to testing-planner on #715 6883358041.

Roadmap §12.5 done item 1: "'Works from content alone' is proven by a named probe: a test kind declared only in content, with no code change, perceives, eats and fights by its declarations."

HELD (rpg-planner, 2026-11-15). This probe is the milestone's done-proof. It must pass on the M1 record commit and would only fail today, because #781 (the decision-73 step) is open and no retirement has landed. rpg-planner says when the retirements reach the stage where it can go green, and testing-planner dispatches then.

## Scope
- One test in tests/integration/, through the real kernel. A test kind is declared only in test content (a test content pack or fixture, nowhere under src/). The test checks that the kind perceives, eats and fights by its declarations.
- Each behaviour is asserted from typed records (perception, consumption, combat events), not from log strings.
- rpg-planner signs off on the test kind's declarations at dispatch.

## Out of Scope
- Any src/ change. If the kind can't be made to work without code, that is a finding for the retire ticket, not a fix here.
- The name-check probe (the parent ticket).

## Acceptance Criteria
- [x] AC1: The content-alone probe passes on the milestone 1 record commit. (e5ba1823ee29baf9bee12a31e16d0d753d82d4c0: CI run 51783980390, job Integration 160090110736, 7 collected from the probe file, 7 passed, 0 skipped.)
- [x] AC2: (2026-12-28: `test_the_kind_is_named_nowhere_under_src`.) The test kind and its declarations live only in test content. A check in the test asserts that the kind's id appears nowhere under src/.
- [x] AC3: (2026-12-28: #1097 comments 8061663029 and 8062689926.) rpg-planner's sign-off on the declarations is recorded in the PR (comment id).

## Related Tickets
- TCK-20261225-M1-PROBE-TEST-AND-FIRST-DISCLOSURE-DRAFT
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261109-M1-NO-NAME-CHECKS-PROBE-AND-CONTENT-ALONE-KIND-PROBE (parent, now the name-check probe only)
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES

## Related Docs
- docs/plans/systemic_world/roadmap.md (§12.3, §12.5)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261115-M1-A-TEST-KIND-DECLARED-ONLY-IN-CONTENT-PERCEIVES-EATS-AND-FIGHTS/

## Related Code Areas
tests/integration/, test content (read-only for src/)

## Assumptions / Open Questions
- Released by rpg-planner on 2026-12-25 (relayed by rpg-planner-ubuntu; confirmed to the implementer by codebase-planner): the hold of 2026-11-15 is lifted for a first run. Implemented by codebase-implementer on loan.
- The 2026-11-15 line 'dispatch waits for rpg-planner's go, relayed to testing-planner' is met by the release above.

## Implementation Notes
- 2026-12-25: declarations signed off by rpg-planner, #1097 comment 8061663029, with three controls (diet emptied; alignment neutral with legacy_engine_bucket left at MONSTER_HORDE; the worker beyond sight). Eating from a corpse is not needed. The test is written under TCK-20261225-M1-PROBE-TEST-AND-FIRST-DISCLOSURE-DRAFT; this ticket stays open until the probe passes on the milestone 1 record commit (AC1).
- 2026-12-25: first run of the fight case red. Two declarations changed after it, each with rpg-planner's yes (relayed by rpg-planner-ubuntu): `stat_profile` goblin_scout_base -> orc_brute_base, because own power 12.5 was in band 0, a tie is "cannot overcome", so the kind could beat no one; `need_profile` humanoid_survival -> carnivore_survival, because safety "high" (0.9) is over the retreat line 0.75 and the safety retreat does not read power (TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN). The treatment and both fight controls now assert can_overcome in their set-up. The first test-code error (`combat.fight` for `combat.fight_record`) was also fixed. Nothing else changed; 7 of 7 pass. rpg-planner's sign-off of the two changed declarations: #1097 comment 8062689926.
- 2026-12-26: rerun by codebase-implementer on main 19770e06f (scored brain, #1394), scratch copy. With `need_profile` humanoid_survival back: 7 of 7, the kind strikes, so the safety-retreat cause is closed for it. With `stat_profile` goblin_scout_base back: the fight cases still fail in set-up (own power 12.5, own band 0 against 1, can_overcome False). rpg-planner: right as it is, a scout that judges itself weaker and has taken no hit starts no fight; the test stays as committed.

## Test Summary

## Files Changed

## Completion Summary
Closed on 2026-12-28 (rpg-planner). All three criteria are met: 7 tests passed in CI run 51783980390; the check that no src file names the kind exists (`test_the_kind_is_named_nowhere_under_src`); sign-offs #1097 8061663029 and 8062689926. Left over: Tick criteria 2 and 3 when closing. No code was written and no test was run for this closing.
