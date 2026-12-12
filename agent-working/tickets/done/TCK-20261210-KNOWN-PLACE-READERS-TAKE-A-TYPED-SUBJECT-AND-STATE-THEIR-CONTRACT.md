---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT
phase: done
date: 2026-12-10
tags: []
---

# TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT

## Title
The two known-place readers take a typed subject, say only their contract, and the place-id prefix contract is tested

## Status
DONE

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
- Possible follow-up, no edit here: src/engine/known_places.py still has 25 `subject: Any` / `entity: Any` signatures (perceive_places, _candidates, _diet_place_classes, _class_perceived, searchable_classes, non_searchable_pairs, search_probe, perception_probe, _miss_reason, missed_in_swept_cell, uncovered_food_in_area, late_cover_in_area, arrival_places, _sight_sees_empty, gone_places, _person_places, _homed_places, starting_places, with_known_places, _usable_node, _usable_carcass, _usable_building, _place_usable, known_place_of, known_nodes_view). They could take HasCognition (or a wider Protocol with navigation/biology) in a later ticket; their bodies read more than `.cognition`.
- Prefix contract: tests/unit/engine/test_place_id_prefix_contract.py (5 tests). The sight map `_SIGHT_CLASS` in the writer is a second spelling of the convention (prefix words without the colon); it is not under test here.

## Test Summary
Written at close 2026-12-10 (labels: executed = run on the host under the cited S9; inspected = read only).
- Kit r1_kit_v1.sh sha 55f8346bb087621de2d2cdfe49b18e40c6f95a94d709bd103abf9fe71c0ac6a0, S9 #1045 7575476399, head 6710fa071855fda8f76c8f67f3e215a623595841, one fresh git archive, mypy 2.4.1, pytest 9.2.0 (executed). Log r1_run_v1.log sha 759e13a7aaad.
- New file tests/unit/engine/test_place_id_prefix_contract.py: 5 passed on the unmutated head (new_head.out 6649072c0257).
- Four mutant cells in the archive, each matching its expected table: M1 building id loses its prefix: writer test red only (mut_M1.out 39fc2a5ce591); M2 carcass entry dropped from PLACE_ID_PREFIX: writer, map and roundtrip red (ceca3ead9ebf); M3 "node:" to "nodes:": writer, roundtrip and order red, map and protocol green (528caaed0f11); M4 sort key place_id only: order red only (eaf3ede06b82). The protocol test stayed green in all four.
- tests/unit/engine whole: 1946 passed, 3 skipped (4f2c793e38ef). The grep list of 59 files naming the readers, known_places or cognition (72 files, 13 inside tests/unit/engine, list sha bab5836db433): 485 passed, 1 xfailed (8e4dc58d87f9). tests/architecture: 273 passed (a0d6a0812902).
- mypy_gate, fresh cache: 0 new errors, baseline 1332 (mypy_summary.md c27617ea25c6). Import contracts with lint-imports 2.17: 17 kept, 0 broken (08fab10e4c27).
- No failing id; no existing assert changed; no proof digest moved (the digest tests in tests/unit/engine and tests/architecture passed unchanged).
- Not run: the full tests tree (the S10 / CI lane's). done_checker and the mechanism advisory at close: see the Completion Summary.

## Files Changed
Against origin/main ce585dda0: src/core/cognition.py (+14/-8: the HasCognition Protocol and the two reader signatures and docstrings), tests/unit/engine/test_place_id_prefix_contract.py (new, 5 tests), this ticket, its three staging artifacts (now in stored_artifacts), docs/REGISTRY.yaml, and the agent-monitoring shards. No other src file; no registry, config or data file.

## Completion Summary
The two known-place readers (known_place, known_places_of in src/core/cognition.py) take a HasCognition Protocol instead of Any, their docstrings state the contract only (the sort sentence included), and the place-id prefix convention is tested: every id the writer produces carries its class prefix, the map has one entry per class, each class's places come back for that class only, and node:9 sorts before node:10; four mutants each turn the named test red. No behaviour change and no digest moved. Landed head: see the PR. The 25 remaining subject: Any signatures in src/engine/known_places.py are listed in Implementation Notes as a possible follow-up.
Close checks (2026-12-10): done_checker_static --ticket-id: RESULT PASS (migration, ticket, working_log row and registry entry PASS; the test_plan Proof Plan advisory was answered by adding a Proof Plan section to the stored test_plan). Mechanism advisory (report-only): it names declared_cognition_schema, role_fit_preference, committed_intentions and known_places, because src/core/cognition.py changed. The change is a Protocol, two signatures and docstrings with no behaviour change, so I judged no entry needs an edit; the known_places entry (rpg-planner's file) could mention the typed readers if wanted.
