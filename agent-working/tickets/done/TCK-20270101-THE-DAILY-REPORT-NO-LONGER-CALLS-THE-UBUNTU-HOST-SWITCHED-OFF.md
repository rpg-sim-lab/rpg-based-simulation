---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-DAILY-REPORT-NO-LONGER-CALLS-THE-UBUNTU-HOST-SWITCHED-OFF
phase: done
date: 2027-01-01
tags: [ai]
---

# TCK-20270101-THE-DAILY-REPORT-NO-LONGER-CALLS-THE-UBUNTU-HOST-SWITCHED-OFF

## Title
The daily report no longer calls the ubuntu host switched off

## Status
DONE

## Tier
hotfix

## Type
config

## Priority
P3

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
The lead reported that the ubuntu host is on again since 2027-01-01 and asked whether the daily agent report would describe it wrongly.

## Scope
The entry for ubuntu under `switched_off` in the report's rules file.

## Out of Scope
The report still counts only the host it runs on; it has no numbers from ubuntu.

## Acceptance Criteria
1. The report does not say that ubuntu is switched off.
2. It warns that numbers from ubuntu are missing, as it did before the host was switched off.

## Related Tickets
TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/daily_report_rules.json

## Assumptions / Open Questions
If the host is switched off on purpose again, the entry comes back with the new date.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/agent-monitoring/daily_report_rules.json:68` still named ubuntu as switched off since 2026-12-27, so each report would state that although the host runs.

## Approach
The entry is removed; the code for a switched-off host stays.

## Revert Path
Revert the commit.

## Implementation Notes
None.

## Test Summary
The three daily report test files pass; they cover a host with and without the entry.

## Files Changed
tools/agent-monitoring/daily_report_rules.json

## Completion Summary
The daily report says that numbers from ubuntu are missing, not that the host is off.
