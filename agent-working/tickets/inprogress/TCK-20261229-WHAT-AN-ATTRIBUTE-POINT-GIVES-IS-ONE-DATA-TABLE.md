---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE

## Title
What an attribute point gives is one data table

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 16; src 100-250; layers 3

## Request Summary
Approved by the owner on 2026-12-29 (#1093 8171585807, page "The nine attributes", version 2): everything a point gives is a number in one data table, so it can be tuned without code. This change moves today's numbers there and alters no result.

## Scope
1. One content file with a row per use: attribute, what it changes, how, and for "adds" the amount per point, where counting starts and the most it may add.
2. Today's uses in combat stats move there: health from vitality and endurance, attack from strength, defence from vitality, dodge from agility.
3. A wrong name or number stops the load with a message that names file and row.

## Out of Scope
New uses and new numbers: magic, quickness, grazing, stamina, carrying, sight and the shares of time come with their own changes, each as rows. The limits of thought (plans, leads, worries) stay in code until intelligence and wisdom open.

## Acceptance Criteria
- Two worlds of two seeds each give the same state hash at the end before and after.
- Changing an amount in the file changes the body, without code. A test does it for every field of a row.
- An unknown attribute, unknown target, unknown way, a repeated pair, two ways for one target or a limit whose sign goes against the amount stops the load.
- No amount per point for these four stats is left in code.
- The PR body says that no result changes.

## Related Tickets
- Builds on TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS.
- TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE, TCK-20261228-RUNNING-COSTS-BREATH, TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE and TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS add or move rows.
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
Mechanics Bible 01 (derived combat stats) and 02 (damage formula), the damage formula contract, the attribute progression contract.

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE/`

## Related Code Areas
The derivation of combat stats, the blow choice, the damage sum, the builder.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new state. Content, read at load.

## Problem
The amounts per point are written in code, in several places, so balance needs a code change.

## Approach
One content family; the one home of attribute terms reads it.

## Revert Path
Revert the PR; no save is touched.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
