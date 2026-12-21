---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-THE-STATE-DIGEST-PROBE-RECORDS-A-SINGLE-MEMBER-ENUM-AS-CONSTANT-NOT-UNEXERCISED
phase: done
date: 2026-12-17
tags: [testing, architecture]
---

# TCK-20261217-THE-STATE-DIGEST-PROBE-RECORDS-A-SINGLE-MEMBER-ENUM-AS-CONSTANT-NOT-UNEXERCISED

## Title
The state-digest probe records a single-member enum as constant, not unexercised

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
PR #1154 adds `AreaSearch.intent_kind`, a `SearchIntentKind` enum that has one member (owner #1093 7800077363). `test_state_digest_covers_every_field` reported the field as "unexercised (synthesis failed: single-member enum)". testing-planner ruled on 2026-12-17 (message to rpg-planner) that #1154 may pin it in the `unexercised` list as a one-time exception to "the list can only shrink". This ticket removes the need for that exception.

## Scope
1. `tests/architecture/state_digest_probe.py`: a single-member enum field gets the status `constant`, not `unexercised`. A one-member enum cannot carry run information, so it cannot make two runs diverge. A `constant` path is reported and needs no allowlist row. Once the enum has a second member, the probe synthesizes a change as usual.
2. `tests/architecture/test_state_digest_covers_every_field.py`: accept `constant`. A pinned `unexercised` row whose path is now `constant` fails with "remove it".
3. Remove the #1154 `area_searches[].intent_kind` row from `unexercised` in the same change, and update the allowlist header ("can only shrink" holds again, with no exception).

## Out of Scope
Other synthesis failures (Any-typed fields).

## Acceptance Criteria
- AC1: unit case: a single-member enum field gets `constant`; with two members it is exercised.
- AC2: the #1154 pin is gone and the test passes on the branch.
- AC3: the `unexercised` list size on the branch is at most its size before #1154.

## Related Tickets
TCK-20261103-STATE-DIGEST-MAY-OMIT-FIELDS-THAT-DECISIONS-READ (probe origin); TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES (#1154); TCK-20261217-AREA-SEARCH-SECOND-KIND-NEEDS-POLICY-SIGHT-AND-BRAIN-CHOICE.

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tests/architecture/state_digest_probe.py; tests/architecture/test_state_digest_covers_every_field.py; tests/architecture/state_digest_allowlist.yaml.

## Assumptions / Open Questions
Starts after #1154 merges. Outside M1's critical path. pytest runs need rpg-planner's HOST GO.

## Durable state, lifecycle and clocks
None (test tooling).

## Problem
tests/architecture/state_digest_probe.py:200 raised `Cannot("single-member enum")`, which `probe_state` filed as `unexercised`. A field that cannot change is reported as an unproven digest gap, and the "can only shrink" pin then needs an exception.

## Approach
Make single-member enum a probe status, not a synthesis failure.

## Revert Path
Revert the PR; restore the pinned row.

## Implementation Notes
- `state_digest_probe.py`: new `Constant(Cannot)`, raised for a single-member enum; `probe_state` records it as status `constant`; `merge` lets any exercised status beat `constant` or `unexercised` (`WEAK`).
- `test_state_digest_covers_every_field.py` needed no logic change: `constant` is not in `exercised_now`, so it needs no pin, and a pin on it fails with "pinned as unexercised but is exercised now (constant); remove it from `unexercised`". One test added.
- The #1154 `area_searches[].intent_kind` row is removed from `unexercised`; the list is back to its pre-#1154 size (AC3).
## Test Summary
Not run locally: rpg-planner refused a host slot (q94 running); CI on the PR is the run: test.yml run 50272268011 on head f0d5271bb, all jobs success (Architecture / docs / static, Unit core/world, gameplay, infra/observability). The covers test (real sample worlds) passed with the #1154 pin removed (AC2); the unexercised list is back to its pre-#1154 size (AC3); the new unit cases cover AC1.
## Files Changed
- tests/architecture/state_digest_probe.py
- tests/architecture/test_state_digest_covers_every_field.py
- tests/architecture/test_state_digest_probe_perturb.py
- tests/architecture/state_digest_allowlist.yaml
## Completion Summary
A single-member enum field is reported `constant`, needs no row, and is probed normally once it gains a second member. The #1154 one-time pin is gone.
