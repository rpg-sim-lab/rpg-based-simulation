---
status: active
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
