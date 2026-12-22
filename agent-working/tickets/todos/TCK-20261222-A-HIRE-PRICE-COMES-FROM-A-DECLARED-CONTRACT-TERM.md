---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-HIRE-PRICE-COMES-FROM-A-DECLARED-CONTRACT-TERM
phase: open
date: 2026-12-22
tags: []
---

# TCK-20261222-A-HIRE-PRICE-COMES-FROM-A-DECLARED-CONTRACT-TERM

## Title
A hire price comes from a declared contract term, not from a role

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 6; src 1-150; layers 2

## Request Summary
R3b removed the hidden 20-gold cost charged to SHOPKEEPER partner candidates (divergence 2.285). Every candidate now has cost_gold 0, so the HIRE_SUPPORT posture in cooperation is unreachable.

## Scope
A candidate that sells help declares a price in a typed contract term; PartnerCandidate.cost_gold reads it; the fit evaluator applies an affordability penalty from the same term.

## Out of Scope
Any role- or kind-name rule.

## Acceptance Criteria
- HIRE_SUPPORT is reachable through a declared term (test).
- A requester that cannot afford the term is penalised (test).

## Related Tickets
- TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED

## Related Docs
- docs/guidelines/intentional_divergences.md 2.285

## Related Stored Artifacts
None.

## Related Code Areas
src/domains/cooperation/

## Assumptions / Open Questions
Who declares the price, and where it lives, is a design question for rpg-planner.

## Durable state, lifecycle and clocks
The declared term is durable contract state; lifecycle to be designed.

## Problem
No body can be hired: the only price was a role-number rule.

## Approach
A typed contract term carries the price.

## Revert Path
Revert the change; candidates return to cost 0.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
