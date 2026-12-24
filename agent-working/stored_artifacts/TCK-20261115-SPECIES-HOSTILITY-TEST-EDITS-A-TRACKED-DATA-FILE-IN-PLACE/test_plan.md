---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-SPECIES-HOSTILITY-TEST-EDITS-A-TRACKED-DATA-FILE-IN-PLACE
phase: done
date: 2026-12-24
tags: []
artifact_type: test_plan
---

# Test Plan

## Proof Plan
- Level: the slow test itself (integration), in one host job; slow tests do not run on PR CI.
- Proof kind: before and after run of the same test, plus a forced kill.
- Oracle source: the per-seed engagement counts of the base commit; the tracked file's bytes and `git status`.
- Expected effect: both runs pass with equal per-seed counts; after a kill in the second variant the copy holds the added row and `git status data` is empty.
- Selected commands: `python -m pytest tests/integration/lab/test_species_relations_metamorphic_validation.py -s`.
