---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED

## Title
A refused way does not rest the place, and a rejection-backoff end is typed

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Route
R3

## Estimate
files 24; src S; layers 2

## Request Summary
PR A of the search plan: two gaps in the shared errand step, closed before a second errand uses it, after splitting the step's settings from curiosity's bid and options.

## Scope
1. `errand_settings` keeps `look_ticks` and `rest_ticks`; a new `curiosity_settings` family holds the bid numbers and option rows. No behaviour change.
2. `WAY_CLOSED` no longer rests the place; the curiosity scorer skips a place whose way is refused.
3. The rejection backoff ends a project `REJECTED_OUT` with its tick, for every kind; that end rests an errand's place.

## Out of Scope
The search itself (PR B); blocker stamps on a backoff end and the untyped shopping abandon (draft ticket in the parent's artifacts); any number.

## Acceptance Criteria
- [ ] The two settings records load with the same values and each is part of the catalog fingerprint.
- [ ] A closed way does not rest the place, and a place whose way is refused is not bid.
- [ ] A backoff abandon carries `ended_by` `REJECTED_OUT` and `ended_tick`, for more than one kind; an errand's place rests; no blocker is written.

## Related Tickets
- TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN (parent)
- TCK-20261226-A-BACKOFF-END-STAMPS-NO-BLOCKER-AND-A-SHOPPING-ABANDON-IS-UNTYPED (draft, not filed)

## Related Docs
docs/mechanics/04_strategic_cognition.md §16; docs/guidelines/intentional_divergences.md 2.303, 2.307

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED/; agent-working/stored_artifacts/TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN/

## Related Code Areas
src/strategy/errand.py, src/ai/goals/curiosity_scorer.py, src/content/, src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
The design-fit review asked by the parent plan is outside this ticket's record.

## Durable state, lifecycle and clocks
No new field. `ended_by` and `ended_tick` gain a writer (the backoff), so world hashes may move. The catalog fingerprint changes. The rest after an end is read from the ended record against `rest_ticks`.

## Problem
A way that closes rests the place for 2400 ticks although the way has its own memory and review time, and a backoff abandon leaves no record of why or when.

## Approach
Drop `WAY_CLOSED` from the resting ends and ask `propose_target` before bidding a place; end the backoff through `end_record`. Left out: blocker stamps on that end.

## Revert Path
Revert the pull request; a save holding `REJECTED_OUT` would not load on the older code.

## Implementation Notes
- `curiosity_settings` (new module, family, matrix entry, mechanisms entry); `ErrandOptionRow` renamed `CuriosityOptionRow`; `strategy/errand.py` imports nothing of curiosity's.
- `curiosity_scorer._candidates` asks `propose_target` with the curiosity walk purpose.
- `intelligence.py` backoff uses `end_record`; `ProjectEnd.REJECTED_OUT` added; the `last_project_end_tick` comment cites the draft ticket.
- `make knowledge-index-update` not run.

## Test Summary
Result: no tests run (host queue); code health check rc 0 (2 new and 2 worse rows, all jscpd report-only); rc 0 again on the head merged with main (5f60d6ae54).
Two test expectations changed (planner-approved, not yet run):
- `test_errand_step.py`, rest test: old, a `WAY_CLOSED` end rests the place; new, the row is gone and `test_a_closed_way_does_not_rest_the_place` expects no rest. Why: planner ruling, no rest on a refused way. The refused-way memory now protects the place: `test_curiosity_scorer.py` shows it is not bid while refused and is bid again at the review tick, also after a `WAY_CLOSED` errand record.
- `test_project_end_record.py`, `ProjectEnd` values: old, without `REJECTED_OUT`; new, with it. Why: planner ruling, the backoff end is typed.

## Files Changed
- data/content/strategy/curiosity_settings.yaml
- data/content/strategy/errand_settings.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/content_usage_matrix.md
- registries/mechanisms.yaml
- src/ai/goals/curiosity_scorer.py
- src/content/curiosity_settings.py
- src/content/errand_settings.py
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/settings_schema.py
- src/core/strategic.py
- src/strategy/errand.py
- src/systems/strategic_systems/intelligence.py
- tests/mechanic_scenarios/test_a_body_sets_out_for_a_place_it_knows.py
- tests/unit/ai/goals/test_curiosity_scorer.py
- tests/unit/content/test_errand_settings.py
- tests/unit/engine/test_errand_step.py
- tests/unit/strategic/test_project_end_record.py
- tests/unit/strategic/test_rejection_backoff.py
- agent-working/stored_artifacts/TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED/test_plan.md
- agent-working/tickets/done/TCK-20261226-A-REFUSED-WAY-DOES-NOT-REST-THE-PLACE-AND-A-BACKOFF-END-IS-TYPED.md

## Completion Summary
PR A is implemented in three commits: the settings split, no rest on a refused way, and the typed `REJECTED_OUT` end. Not yet verified by any test run, so the criteria stay unchecked.
