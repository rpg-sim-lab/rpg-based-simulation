---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS
artifact_type: test_plan
phase: done
date: 2026-12-20
tags: [testing]
---

# test_plan for TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS

## Proof Plan

- Level: unit and architecture tests on GitHub CI; the scan reads source as AST, so no host slot and no local pytest.
- Proof kind: positive and negative scan cases on a tmp tree; the real tree equals the pinned rows; one mutation-style case that adds a call in a tmp gating module and gets the "new faction-verdict decision" failure.
- Oracle source: rpg-planner's site list v1 (sha 30ce9d32), which lists every site and its reason; the Bible and parity ledger define the behaviour, not these tests.
- Expected effect: green on main's 30-row list (29 after the excluded internal), red when a new callee call, a higher count, a removed site, or a stale excluded entry appears.
- Selected commands: `gh workflow run test.yml --ref <branch>`; its architecture and tools lanes run the new tests.

## Cases
Positives: direct call; aliased import; attribute call; same-faction compare (two `get_faction_id_str` calls compared with ==, !=, is, is not); nested function reported as dotted scope; a count of two.
Negatives: a call outside a gating package; a faction-id read that is not compared; a compare of one faction-id call with a constant; a def of a callee (a definition is not a call); a different name that only contains a callee name.
Pinned test: new site; higher count; gone site; lower count; stale excluded entry; row without reason or ticket; excluded entry matches.
Ride-along: `merge()` with constant vs unexercised.
