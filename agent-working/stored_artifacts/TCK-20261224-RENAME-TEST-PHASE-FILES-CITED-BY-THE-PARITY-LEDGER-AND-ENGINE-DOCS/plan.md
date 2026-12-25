---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261224-RENAME-TEST-PHASE-FILES-CITED-BY-THE-PARITY-LEDGER-AND-ENGINE-DOCS
artifact_type: plan
date: 2026-12-24
tags: []
---

# Plan

Written at close, not before the work.

1. Batches 7 and 8 of the parent plan (`TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST`, 33 files): `git mv` from its tables, one commit per batch.
2. Replace the old names in the files that cite them: parity ledger, engine and other docs, tools tests, the workflow comment, the mutation record's two path lists. Paths only.
3. Remove the renamed files from `KNOWN_OFFENDERS`; the two files with a comment stay.
4. Merge main, search the old names again, open the PR for an owner merge.

Scope guard: no `src/`, no `data/`, no change to what a test asserts.
