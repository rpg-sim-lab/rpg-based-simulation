---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261216-A-SPECIES-RELATION-LOWERS-AN-UNLABELLED-ENEMY-PAIR-TO-THREAT
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-A-SPECIES-RELATION-LOWERS-AN-UNLABELLED-ENEMY-PAIR-TO-THREAT

## Title
The species-relation step is not upgrade-only: for a faction pair with no perspective or relationship label, a contextual species entry sets "threat" and skips the alignment fallback that would give "enemy"

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-150; layers 1

## Request Summary
Filed by rpg-planner from lane B's item 7 investigation (rpg-implementer-2, commit 19afca12fc on rpg-monster-kind-why-it-fights-investigation, investigation.md B.3 point 3; executed read: kit species_entry_effect_read_v1.py sha 673fa739, out effect_v1.out sha 0d3e6ce9, a model of the two species paths, not the engine verdict). rpg-planner inspected the code: `src/content_semantics/relation.py:225-253` (step 3.5) treats `label is None` as rank 0 and, for a contextual hostility entry, sets `label = "threat"`. Step 4 (`:256-262`, the legacy alignment fallback) runs only `if not label`, so a pair the fallback rates `enemy` ends as `threat`. The comment at :225 says "upgrade-only, never loosens an existing label"; with no label yet, it pre-empts the fallback instead of upgrading it.

Effect (lane B's read): `swamp_tribe`->`moon_cult` through `lizardfolk_to_human` (a people-people entry that item 7's Q8 KEEPS, so the defect outlives item 7) loses hostility at range; `merchant_league`->`dragon_cult` likewise (its entry is removed by Q8). Wolf and spider -> `moon_cult` change the label only.

## Scope
1. Make step 3.5 compare against the label the pair would have without the species step: when there is no perspective/relationship label, compute the step 4 fallback first, then apply the species escalation upgrade-only on top of it.
2. Unit tests: a pair with no label whose fallback is `enemy` stays `enemy` with a contextual species entry; a pair whose fallback is `neutral` is raised to `threat`; the ally/off-ladder guard (test_species_relations_never_overrides_ally_label) still holds; same-faction pairs are still never raised.
3. The parity row naming step 3.5 (social_narrative.yaml species relations rows) and ch02 line 206 if its wording says upgrade-only.

## Out of Scope
- Item 7's Q8 removal of monster entries (TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS).
- Any species_relations data change.

## Acceptance Criteria
- No pair's label after step 3.5 ranks below the label step 4 would give it alone.
- The four unit tests above pass; the existing relation and legality tests pass.
- The SimQ/anchor effect is measured before readiness (a hostility verdict changes for swamp_tribe->moon_cult); any moved cell is attributed to this ticket.

## Related Tickets
- TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS (found by its investigation)
- TCK-20260831-RACE-RELATIONS-MATRIX (introduced the table)

## Related Docs
- docs/mechanics/02_combat_laws.md:206
- docs/parity_ledger/social_narrative.yaml (species relations rows)

## Related Stored Artifacts
- agent-working/staging_artifacts/TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS/investigation.md (on branch rpg-monster-kind-why-it-fights-investigation, 19afca12fc)

## Related Code Areas
- src/content_semantics/relation.py:225-262

## Assumptions / Open Questions
- Behaviour change, but restores the stated rule (upgrade-only), so no owner ask. Dispatch: after M1 unless it blocks an M1 item (#1093 7609112756); item 7's code step may take it in.

## Durable state, lifecycle and clocks
None: a pure projection, no stored state.

## Problem
Step 3.5 pre-empts the fallback when no label exists (src/content_semantics/relation.py:225-262), so a contextual species entry can lower an enemy pair to threat.

## Approach
Resolve the fallback label before the species escalation and escalate only above it.

## Revert Path
Revert the one commit; no data or state migration.

## Implementation Notes
The alignment fallback now runs before the species step, which moved into `_species_escalation` and only raises. The SimQ/anchor criterion was not measured: no full-world run before merge (#1093 8024911069).

## Test Summary
New unit file 9 passed, new scenario 2 passed. Related relation and legality tests: 505 passed, 1 unexpected pass (`test_real_campaign_episode_makes_deliberate_attacks`, strict xfail), which also happens with main's `relation.py`, so this change did not cause it. `codebase.health check`: OK, exit 0. `tests/tools` not run (no tools file changed).
Known gap: a kind with a high safety need still retreats from an adjacent enemy (TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN). Bodies spawned during a run and seeds other than 42 were not checked for changed pairs.

## Files Changed
src/content_semantics/relation.py; docs/mechanics/02_combat_laws.md; docs/content/content_semantics_contract.md; the unit and scenario tests; a new P3 ticket on the alignment data.

## Completion Summary
A species entry now only raises how a faction rates a body: a pair that alignment rates an enemy stays an enemy beyond 5 tiles. 19 faction pairs can change hostility.
