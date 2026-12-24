---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-SPECIES-HOSTILITY-TEST-EDITS-A-TRACKED-DATA-FILE-IN-PLACE
phase: inprogress
date: 2026-12-24
tags: []
---

# Test Plan

## Proof Plan
Level: the slow test itself, in one host job (slow tests do not run on PR CI).
- Before (tree of the base commit) and after (branch head): expected effect, both pass with the same per-seed engagement counts.
- Forced kill in the second variant: expected effect, the copy differs from the tracked file and `git status data` is empty.
Selected command: `python -m pytest tests/integration/lab/test_species_relations_metamorphic_validation.py -s`.
