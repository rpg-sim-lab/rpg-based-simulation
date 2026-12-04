---
status: active
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261201-THE-READ-ONLY-VIEW-DROPS-A-BODYS-STATUS-EFFECTS
phase: open
date: 2026-12-01
tags: []
---

# TCK-20261201-THE-READ-ONLY-VIEW-DROPS-A-BODYS-STATUS-EFFECTS

## Title
The read-only view deletes a body's status effects when its wounds or scars are lists

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-12-01, post-M1, not HARD, on rpg-designer's ruling (drafts/rpg-designer-act-strip-services-rows-ruling.md, 7c86751e).

- INSPECTED on bb1e4a661 by the designer, and executed once by lane A (repro row I1: the stun was gone before any phase read it). `AuthoritativeState.to_readonly` replaces `self.entities` in place with the read-only bodies, and `EntityState.to_readonly` sets `status_effects=[]` when `wounds` or `scars` isn't yet a tuple (src/core/state.py:1044-1047). So the authoritative state is written outside the apply path, silently.
- Latent: no code in src constructs a StatusEffectUpdate (text search by the designer), so no stun or freeze arises in play today.
- `status_sleeping` (read by actor_validity) has no writer in src either (text search, designer f7360bf1).
- The parity rows near combat_movement.yaml 1385 and 4300 rest on unit fixtures only.

## Scope
1. A test on main that shows the drop with list wounds and not with tuples.
2. The read-only view keeps the effects (or the fresh containers are normalised first), and never changes the authoritative entities' contents.
3. Second point: no mechanic produces a status effect. Record it as a gap in the parity rows; don't add one.
4. Docs, parity and divergence with it.

## Out of Scope
- Adding any stun or freeze source.

## Acceptance Criteria
- The test is red on main and green after; the two parity rows say what they rest on.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
- overlap scan: search_docs, graphify and a text search of todos for to_readonly/status_effects. Nothing open covers it.

## Related Docs
- docs/parity_ledger/combat_movement.yaml, docs/core/state.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/wear_quest/out_wear_quest_interaction.json (row I1, 66760a9b)

## Related Code Areas
- src/core/state.py

## Assumptions / Open Questions
- Which containers are normalised first: plan time.

## Durable state, lifecycle and clocks
- None new.
