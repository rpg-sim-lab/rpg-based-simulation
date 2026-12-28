---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS

## Title
A body asks for news and is told of a place

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 9; src M; layers 3

## Request Summary
Bodies cannot learn of a place from each other; a known place is only ever written from what the body saw itself. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. The ask option of the curiosity scorer: it asks a body in sight that is awake, not lodged and not in a fight. It competes on the curiosity scale, with no "only when nothing is left to visit" condition. Dropped (planner ruling 2026-12-26, no ticket): walking to an inn or hall to ask, because a visit already takes the body there and it can then ask whom it sees.
2. The other body tells ONE place it knows and the asker does not, if they share a language. It is stored as an ordinary known place with who told it and when, and is worth going to until the body has seen it itself. No lies, no rumours; it can be out of date.
3. "This one knows no more" (a refused ask): no asking anyone again for a day. An ask that was answered rests only the body asked.
4. New durable fact (who told it, when) on a known place: design-fit review on the plan before code; C4 beliefs must be able to use the same record.

## Out of Scope
Paid information. Danger news (separate, later). Walking to a gathering place to ask. Beliefs, trust and false rumours (C4). Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [x] Real kernel, default flags, two kinds or more: a body told of a place walks there afterwards; the control without a shared language learns nothing; a told place that is gone is given up on arrival.
- [x] The record keeps teller and tick through save and load.

## Related Tickets
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS/ (investigation.md, plan.md, test_plan.md)

## Related Code Areas
src/core/cognition.py, src/engine/known_places.py

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
Bodies cannot learn of a place from each other; a known place is only ever written from what the body saw itself.

## Approach
A third act of the errand step, `ask`: walk to a body in sight that can understand the asker; `KnownPlacesPhase` (still the only writer) records one place that body saw itself, with who told it and when. Left out: beliefs, trust, relaying, payment, danger news, walking to a gathering place to ask.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
- Step 3 first: `strategy/errand.ErrandWorld` (engine reads) replaces the `ground` argument; `resting` takes the project kind.
- `KnownPlace.told` and `Told` (core/cognition.py), checkpoint row, hearsay never overwrites (`_write_if_due`), told places are worth a walk.
- `engine/understanding.can_understand` (SOC-06); `engine/news.py` (`can_be_asked`, `willing_tellers`, `tell_candidate`, `heard_place`, the two new `ErrandWorld` reads).
- `ErrandAct.ASK`, `body:<id>` target, `ask_news` row, scorer bid and held bid.
- Beyond the plan: a hostile body cannot be asked in the step and at hearing either, not only in the scorer. Hostility is read through the existing `perceived_hostiles` (no new faction-verdict site).
- Beyond the plan: hearing stops once the brief is met or spent, so an ask yields one place.
- Planner ruling (finished-diff review), replacing the hostility rule above: only the asker's own side stops the choice and the walk; a body that holds the asker as enemy tells nothing and the ask ends REFUSED. Test `test_enmity_held_by_either_side_stops_the_ask` is replaced by three rows in test_news (asker's own enemy; private grudge still picked; grudge hears nothing, REFUSED).
- Limit: a refusal rests every ask, whatever was asked for (keyable later on the brief's classes). `tell_candidate` tells places only.
- Planner review: `perceived_hostiles` takes `radius` and `max_targets`, and `willing_tellers` passes the ones it sees with, so every body it could ask is judged (was: top five, so a sixth hostile counted as someone to ask). The review asked for `are_entities_hostile` with `noticing_context_for` per seen body; this does that inside the already pinned site, since a new call in `news.py` is a new faction-verdict site and that list may not grow.
- Planner review: `ask_news` is listed before `search_unknown`, so at bravery 0.5 a body asks first; a braver one searches first. No search scene has a teller, so none was restaged.
- Planner review: `refusal_rests_the_act` became `rests_the_act`, a set of ends (`ask`: REFUSED).
- Approved expectation edits (old; new; why): `resting()` calls in test_errand_step, test_rejection_backoff, test_errand_search (no project kind; `GoalKind.CURIOSITY`; the signature takes the kind). `errand_closed(ground=ground_remains)` in test_errand_search (`world=ErrandWorld(...)`; engine reads are one record). FIELD_RULES field set in test_checkpoint_group_fields (no `told`; `told`; new checkpoint row). test_errand_settings option rows (two; three with `ask_news` second; new row), test renamed to `..._and_the_option_rows`.
- Fingerprint and hash pins: not moved; none is known to differ without a run.
- Parity ledger is left to the milestone.
- Moved onto search B head 54925fbf3 (news's own diff, one commit; the old branch is kept). Conflicts resolved: B's search rules (`can_see_to_search`, the cell walk takes the searched classes, a search with no brief is an error, `neutral_bravery`) stand, with news's `ErrandWorld` and `resting(kind)`; B's new call in test_errand_search now passes `ErrandWorld` and the project kind.
- Events (owner ruling): `fact_told` (teller) and `fact_taken` (hearer) from `observability/extraction/strategy.py`, once per told place new to the hearer's memory. No existing event fitted without moving a score (`belief_assimilated` is read by INFORMATION). No pillar scores them; each has an `unscored_events` reason in `config/simulation_quality/scoring_weights.yaml` (as have B's `search_started`/`search_ended`, added on the search branch).
- Reviewer repairs (listed in the plan's Deviations): gone and set-out places are not told; enmity asked from both sides through `perceived_hostiles` (no new site), so a side that does not perceive the other holds no enmity; the asker is tested like the teller; refused way skipped; missing content raises.
- `is_lodged` in `can_be_asked` changes nothing through `willing_tellers`: `SpatialGrid` and `_felt_hit` leave a lodger out, and a lodged asker perceives nobody. Kept so the named predicate states the whole ruled condition.
- Expectation changes to this ticket's own tests: the `no_such_kind` row of test_understanding now expects a raise; `test_a_hungry_asker_eats_first` is replaced by a stronger scene, plus a danger scene. The hungry asker's scene failed in q952 (the body was told before its next brain turn, the walk being shorter than the 10-tick cadence); the teller now stands 7 east and 7 south (2f5cb9c2f), assertion unchanged.
- Merged main 5561bdd4c (goal names) with search B's commit 823c3ad58 as the merge base: no hand conflict in src.
- Design-fit verdict on the plan (8fdc8a4b29): FIT. Finished code: FOLLOWS THE DESIGN (planner review).

## Test Summary
Host run q952 on 075683de9: 19352 collected; units 15789 passed; integration 1485 passed; integrity 31 and architecture 409 passed; mypy nothing new; code health and 17 import contracts green. Mechanic scenarios 857 passed, 2 failed (the hungry asker, fixed afterwards); simulation_quality 654 passed, 1 failed (a birth test that waits for a birth by chance, TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE, not from this change). The told-walk, no-shared-language and gone-place scenes passed.
The fixed scene and the merge of main are checked by the next host run; its result goes in the PR body.

## Files Changed
- docs/guidelines/intentional_divergences.md (2.309)
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/content_usage_matrix.md
- docs/event_ledger/entity.yaml
- docs/simulation_quality/event_type_coverage.md
- src/observability/extraction/strategy.py
- src/observability/shapers/strategy.py
- tests/unit/observability/test_fact_events.py
- registries/mechanisms.yaml
- data/content/strategy/curiosity_settings.yaml
- src/ai/goals/base.py
- src/ai/goals/curiosity_scorer.py
- src/ai/goals/live_record_route.py
- src/content/matrix_settings.py
- src/content/settings_schema.py
- src/core/cognition.py
- src/core/strategic.py
- src/engine/checkpoint_fields.py
- src/engine/known_places.py
- src/engine/news.py
- src/engine/perceived_neighbours.py
- src/content/schema.py
- config/simulation_quality/scoring_weights.yaml
- tests/unit/content/test_errand_settings.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_errand_search.py
- tests/unit/strategic/test_rejection_backoff.py
- src/engine/understanding.py
- src/strategy/errand.py
- tests/mechanic_scenarios/test_a_body_asks_for_news.py
- tests/unit/ai/goals/test_ask_bid.py
- tests/unit/engine/test_ask_errand.py
- tests/unit/engine/test_errand_step.py
- tests/unit/engine/test_news.py
- tests/unit/engine/test_told_places.py
- tests/unit/engine/test_understanding.py
- agent-working/tickets/done/TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS.md (moved from todos)
- agent-working/stored_artifacts/TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS/test_plan.md

## Completion Summary
Implemented: a curious body can walk to one in sight that understands it and be told one building, stored with teller and tick, then goes to see it. Both acceptance criteria are met in q952; the hungry-asker scene and the merge with main await the next host run. Limits: one building per ask, no relaying, a refusal rests every ask.
