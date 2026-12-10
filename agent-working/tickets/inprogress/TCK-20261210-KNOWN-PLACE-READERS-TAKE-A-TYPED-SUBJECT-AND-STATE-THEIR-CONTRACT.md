---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT
phase: inprogress
date: 2026-12-10
tags: []
---

# TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT

## Title
The two known-place readers take a typed subject, say only their contract, and the place-id prefix contract is tested

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P2

## Request Summary
Readability follow-up from the S2a PR #1087 (merged as cbe8613c4). Owner OK "good" on 2026-12-10, logged at #1045 7573246480 by lead-planner-u24. The source is the lead's review plus an external AI review the owner pasted; both agree. Filed by rpg-planner after the merge, as the owner asked. Not a behaviour change.

Inspected on origin/main cbe8613c4, src/core/cognition.py:
- `known_place(subject: Any, place_id)` (l.355) and `known_places_of(subject: Any, place_class, accept=None)` (l.363) take `Any`.
- Their docstrings carry history (designer ruling 12-08, "the order the intake concern list has always had") as well as the contract.
- `PLACE_ID_PREFIX` (l.352) maps CLASS_BUILDING, CLASS_NODE and CLASS_CARCASS to `building:`, `node:` and `carcass:`. The id convention is checked by nothing.

## Scope
1. A concrete subject type instead of `Any` on both readers. A Protocol, or the entity type if src.core may name it without an import cycle; plan.md picks one and says why. mypy stays clean.
2. Both docstrings trimmed to behaviour and contract: what is returned, the order, no usability filter, read-only, no RNG. The history moves to this ticket's Implementation Notes.
3. One plain sentence on the `(len(place_id), place_id)` sort: it puts `node:9` before `node:10`, which a plain string sort would not.
4. Prefix-contract tests:
   - every place id the writer (src/engine/known_places.py) produces starts with a `PLACE_ID_PREFIX` value;
   - the map has one entry for every place class;
   - a place of each class round-trips: written, then returned by `known_places_of` for that class and by no other class.
5. No extra helper for the `.cognition.memory.spatial.known_places` access chain. The one-reader guard (tests/unit/engine/test_perceived_places_have_one_reader.py) already contains it.

## Out of Scope
- A typed place class on KnownPlace (TCK-20261210-KNOWN-PLACE-CARRIES-A-TYPED-PLACE-CLASS-NOT-AN-ID-PREFIX, cognition backlog).
- Any change to what the readers return, or to their order.

## Acceptance Criteria
- Neither reader takes `Any`; mypy is clean on the changed files (fresh cache).
- The docstrings state the contract only; the sort sentence is present.
- The prefix-contract tests exist and pass, and each fails on a mutant: an unprefixed writer id, a missing map entry, or a wrong prefix.
- No proof digest moves (no behaviour change). The affected test dirs pass: tests/unit/engine, plus every test naming cognition.py's readers or known_places.py.

## Related Tickets
- TCK-20261210-KNOWN-PLACE-CARRIES-A-TYPED-PLACE-CLASS-NOT-AN-ID-PREFIX (the typed-class follow-up)
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (the parent M1 item 4 epic; S2a was PR #1087)

## Related Docs
- docs/mechanics/04_strategic_cognition.md (knowledge management)
- docs/world_rules/knowledge-agency/knowledge-information.md (KNOW-05)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES/

## Related Code Areas
- src/core/cognition.py (l.347-368 on cbe8613c4), src/engine/known_places.py (the writer and `known_place_of`), tests/unit/engine/test_known_place_of.py, tests/unit/engine/test_perceived_places_have_one_reader.py

## Assumptions / Open Questions
- Line numbers are from origin/main cbe8613c4; re-check them at plan time.
- Runs need an S9 and the push an S10, as usual.

## Durable state, lifecycle and clocks
None: no record or field changes.

## Problem
The readers take `Any`, their docstrings mix history with contract, and the id-prefix convention that sorts places by class is untested.

## Approach
Type the subject, trim the docstrings, and pin the prefix contract with tests that fail on a broken writer.

## Revert Path
Revert the commit; no data or digest is involved.

## Implementation Notes
- Written 2026-12-10. Subject type: the Protocol `HasCognition` in src/core/cognition.py (read-only `cognition` property, runtime_checkable). EntityState was not named: state.py imports cognition, so it would be a core-internal cycle and a new import-linter edge (the layers contract counts TYPE_CHECKING imports). plan.md has the reasoning.
- History moved out of the two docstrings: the one-reader allow-list remark (designer ruling 12-08, M1 item 4 S2a): a food site that holds an id reads through `known_place`, never the dict; and the order is "the order the intake concern list has always had", defined once in `known_places_of`. `known_place_of` (the usability reader, src.engine.known_places) is the one that filters; these two do not.
- Possible follow-up, no edit here: src/engine/known_places.py still has about 22 `subject: Any` / `entity: Any` signatures (perceive_places, _candidates, _diet_place_classes, _class_perceived, searchable_classes, non_searchable_pairs, search_probe, perception_probe, _miss_reason, missed_in_swept_cell, uncovered_food_in_area, late_cover_in_area, arrival_places, _sight_sees_empty, gone_places, _person_places, _homed_places, starting_places, with_known_places, _usable_node, _usable_carcass, _usable_building, _place_usable, known_place_of, known_nodes_view). They could take HasCognition (or a wider Protocol with navigation/biology) in a later ticket; their bodies read more than `.cognition`.
- Prefix contract: tests/unit/engine/test_place_id_prefix_contract.py (5 tests). The sight map `_SIGHT_CLASS` in the writer is a second spelling of the convention (prefix words without the colon); it is not under test here.

## Test Summary

## Files Changed

## Completion Summary
