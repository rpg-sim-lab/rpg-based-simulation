---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-MEASUREMENT-STAGE-USES-THE-HOSTS-UV-VERSION
phase: done
date: 2026-12-24
tags: [delivery]
---

# TCK-20261224-THE-MEASUREMENT-STAGE-USES-THE-HOSTS-UV-VERSION

## Title
The measurement stage uses the same uv version as the host and the other workflows

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 1; src none; layers 1

## Request Summary
The measurement stage workflow pinned uv 0.11.21 because that was the development host's version. The host and every other workflow now use 0.14.0.

## Scope
Set both pins in the measurement stage workflow to 0.14.0 and correct the comment beside them.

## Out of Scope
The Python version, the cache setting, any other workflow.

## Acceptance Criteria
- AC1: no workflow pins uv 0.11.21.

## Related Tickets
- TCK-20261224-THE-PINNED-UV-VERSIONS-WRITE-AN-OLDER-LOCK-FORMAT-THAN-DEPENDABOT

## Related Docs
None

## Related Stored Artifacts
None (hotfix)

## Related Code Areas
- .github/workflows/rpg-stage.yml

## Assumptions / Open Questions
The stage installs each arm from that arm's own lock. That uv 0.14.0 reads a lock written by an older uv is assumed, not run.

## Durable state, lifecycle and clocks
None

## Problem
The pin exists so that the stage and the host agree. After the host moved to 0.14.0 they no longer did.

## Approach
Change the two pins.

## Revert Path
Revert the commit.

## Implementation Notes
No test names the version.

## Test Summary
The file parses as YAML. The workflow is started by hand and was not run.

## Files Changed
- .github/workflows/rpg-stage.yml

## Completion Summary
Both pins are 0.14.0 and the comment states the reason without a second version number.
