---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS
phase: open
date: 2026-12-18
tags: []
---

# TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS

## Title
A probe lists every faction-hostility decision left for monster pairs, so a new name-reading decision shows red

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Owner #1093 7836541049 item 1: item 7 (why each monster kind fights) is deferred to P5's lead-in, so milestone 1 closes with monster-pair faction hostility disclosed, not met, against §12.3 ("no decision reads a role, kind or faction name"). The ruling comes "with a disclosure line and a probe that lists the faction-hostility decisions, so any new name-reading decision shows as a red". Filed by rpg-planner under TCK-20261218-ROADMAP-RECORDS-M1-SLIMMING-AND-THE-POST-M1-PATH.

## Scope
1. Find the probe's home first: the item 11 name-check probe (tests/architecture name_switch_allowlist) may already cover faction-name reads; if faction_hostile's id comparisons are not literal name switches, it does not, and a new pinned list is needed. Route the tests/architecture part to testing-planner.
2. The probe enumerates each decision path that reads a faction verdict for a monster pair (faction_hostile before the appraisal, and any other), pins the list, and fails on any entry not in it.
3. A disclosure line for m1_disclosure.md citing the pinned list and the owner ruling.

## Out of Scope
Removing the faction verdicts (that is item 7, at P5's lead-in).

## Acceptance Criteria
1. The pinned list matches the code on the record commit; adding a new faction-name read anywhere in a decision path makes the probe red.
2. The disclosure line exists and names this ticket and #1093 7836541049.

## Related Tickets
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE (needs this before the record)
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
- TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS (item 7, deferred; it retires what this probe pins)
- overlap scan: 2 hits, none duplicate (the grown-monster newborn default is unrelated)

## Related Docs
- docs/plans/systemic_world/roadmap.md §12.5 (amendment 2026-12-18)

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/hostility.py (faction_hostile), tests/architecture/name_switch_allowlist.yaml

## Assumptions / Open Questions
Whether the existing name-switch probe already sees faction-id comparisons decides between extending it and a new list.

## Durable state, lifecycle and clocks
N/A: a test-time probe.

## Problem
Without a pinned list, the disclosed monster-pair faction hostility could grow silently after milestone 1.

## Approach
Pinned list of the remaining faction-hostility decision sites, checked by a test.

## Revert Path
Revert the test commit.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
