---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES
artifact_type: test_plan
tags: []
---

# Test plan: subjects remember the places they perceive as typed known places (S1)

**Written at close (2026-12-07).** Restates the checks that were run; results are in the Test Summary of the ticket.

- Unit: `tests/unit/engine/test_known_places_writer.py` (writer, starting knowledge, newborn home, bound K, tie order, no RNG), checkpoint field rule, digest emit-when-non-empty, content-hotpath and perception calibration fixtures.
- Integration: `tests/integration/optimization/test_force_full_scan_dirty_set_completeness.py` (idle entity with a known place stays out of the dirty set).
- Equality run (executed): twin state hash with known_places masked equals main on the gate worlds, positions and actions equal tick by tick; per-kind bound; starting-knowledge counts.
- Chains (executed): v6 (mypy, architecture 262, mechanic_scenarios 239), v7 (code-health, unit, integration 1148, tools), v8 rerun (anomaly 1, mechanism tests 276, generate_registry 71). Expected red: the anomaly-worker lifecycle flake in the full unit run only.
