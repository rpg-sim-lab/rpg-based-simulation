---
status: active
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES
phase: open
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Title
A body gains XP for surviving a fight, and kill XP reads properties, not roles

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Levelling step 2 of 3. Owner Q1 A "fight + kill XP", #1045 7367991071. Starts after TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA merges. Filed by rpg-planner.

## Scope
- **Fight XP:** a body that takes part in a fight and survives gains XP scaled by the opponent's level against its own. The amounts and the scaling live in the step 1 record. Each grant is applied once per fight and goes through the authoritative reward path (source_kind COMBAT) with a traceable grant record.
- **Kill XP** stays as a bonus on top. The role-keyed multiplier (MONSTER 10 / HERO 20 / other 0) and the hard-coded ×10 sites are replaced by one grant that reads properties of the bodies (level, and whatever property the plan names), never a role or kind name.
- The role-keyed level-up gain branch (evolution.py HERO → AP, else → attributes) is reported in the plan. Replacing it is in scope only if the plan shows it is needed for property-based grants; otherwise it becomes a follow-up ticket.
- **Correctness bar (owner Q3), as hard tests:**
  - level-up at the threshold, with the remainder kept;
  - every XP point traced to a grant;
  - each reward applied exactly once;
  - no grant reads a role or kind name.

## Out of Scope
- Pace tuning (step 3). Values start from a plan-stated first guess, and reach numbers are information only.
- Work, hunting and training XP (owner chose A, not C).
- The caps, chaining and the well-rested ×1.5 (parity triage).

## Acceptance Criteria
1. The four correctness-bar tests pass.
2. A test shows a survivor with no kill gains fight XP, and a dead participant gains none.
3. No grant code reads EntityRole or a kind name. An architecture-style check or test pins this.
4. Expectation changes in existing tests are listed one by one in the PR. Each is an owner ask through rpg-planner before it lands.
5. Bible chapter 01, attribute_progression_contract and progression.yaml are updated in the same change, and the divergence is recorded in intentional_divergences.md (Intentional Gameplay Change).
6. A works/doesn't signal: on a gate-world run under its own S9, the share of fighting survivors with XP > 0 is reported, along with the revert path.

## Related Tickets
Parent TCK-20261202-NO-GATE-WORLD-BODY-SEEMS-TO-GAIN-A-LEVEL-IN-5000-TICKS; step 1 above; step 3 TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS.

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/02_combat_laws.md (victory outcomes); docs/mechanics/attribute_progression_contract.md; docs/parity_ledger/progression.yaml; docs/guidelines/intentional_divergences.md.

## Related Stored Artifacts
levelling_pace_owner_ask.md 3824a998; designer draft e3f3b1a7; trace v3 result fd37d669.

## Related Code Areas
src/engine/combat.py (the grant sites :197, :284, :380, :472, :537); src/engine/combat_rewards.py; src/engine/evolution.py; src/progression/leveling.py.

## Assumptions / Open Questions
- "Takes part in a fight" needs a definition from the plan: dealt or took a blow in an engagement that ended. rpg-designer reviews the definition before code.

## Durable state, lifecycle and clocks
A per-fight participation record may be needed. If so, it gets a typed model, a lifecycle that ends at the grant, and tests (Durable State Rule).

## Problem
XP comes only from kills, so about 3 in 4 bodies never gain any, and the kill grant reads a role class.

## Approach
Fight XP for survivors plus a property-based kill bonus, with values from data.

## Revert Path
Set the fight-XP amounts in data to 0 to restore kill-only behaviour (except for the role → property change), or revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
