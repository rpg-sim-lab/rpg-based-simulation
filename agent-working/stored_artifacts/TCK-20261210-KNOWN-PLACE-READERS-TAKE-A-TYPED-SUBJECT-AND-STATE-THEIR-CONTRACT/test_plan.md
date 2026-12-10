---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT
artifact_type: test_plan
tags: []
---

# Test plan (written 2026-12-10 before code)

New file tests/unit/engine/test_place_id_prefix_contract.py: T-writer, T-map, T-roundtrip, T-order, each with a named mutant (M-unprefixed, M-missing, M-wrong, sort-key) that must turn it red; mutants run only in scratch archives.
Existing: tests/unit/engine whole, every test naming the readers (grep list at the S10), tests/architecture, mypy_gate fresh cache, lint-imports. Acceptance: no digest moves, no existing assert changes.

## Proof Plan
Added at close 2026-12-10 (the plan above was written before the code).
- Level: unit (tests/unit/engine) plus the structural gates (architecture tests, mypy_gate, import contracts).
- Proof kind: contract tests with mutants (a test counts only if its named mutant turns it red).
- Oracle source: the writer's own output (`_candidates`, `arrival_places`) against `PLACE_ID_PREFIX`; the `CLASS_*` constants of src/core/cognition.py for the one-entry-per-class check.
- Expected effect: no behaviour change and no digest move; 5 new tests pass; M1 to M4 turn the named tests red.
- Selected commands: r1_kit_v1.sh (sha 55f8346b), S9 #1045 7575476399.
