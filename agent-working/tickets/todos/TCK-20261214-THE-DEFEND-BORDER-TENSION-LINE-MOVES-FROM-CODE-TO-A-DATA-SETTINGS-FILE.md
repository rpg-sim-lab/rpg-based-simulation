---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-DEFEND-BORDER-TENSION-LINE-MOVES-FROM-CODE-TO-A-DATA-SETTINGS-FILE
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-THE-DEFEND-BORDER-TENSION-LINE-MOVES-FROM-CODE-TO-A-DATA-SETTINGS-FILE

## Title
The DEFEND_BORDER faction tension line (0.5) moves from code to a data settings file

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R1

## Estimate
files 4; src 0-60; layers 2

## Request Summary
Owner #1093 7691779969 (2026-12-14), with the #1128 pin yes: tuning values belong in data/. DEFEND_BORDER_TENSION = 0.5 lives in src/core/faction_thresholds.py (added by #1128, read by src/engine/faction_decision.py:145 and the observability tension emitters). Work it together with TCK-20261214-FACTION-TENSION-ONLY-RISES-SO-WHOLE-RUN-NEUTRALITY-AND-OSCILLATION-CANNOT-SCORE, after M1.

## Scope
1. Put the value in the faction settings data file (or a new one next to it), loaded through the existing settings/registry path.
2. Make faction_decision and both tension emitters read the loaded value. The import boundary holds (observability does not import src.engine).
3. A bad or missing value fails at catalog load, not at first use.

## Out of Scope
- Changing the value. The TRADE_ROUTE < 0.3 literal is the design ticket's call.

## Acceptance Criteria
- No 0.5 tension literal left in src for DEFEND_BORDER; a test proves the loaded value drives both the decision and threshold_crossed.
- Behaviour unchanged: the characterization corpus hashes are equal, and so is a SimQ offset-0 FACTION sample.

## Related Tickets
- TCK-20261214-FACTION-TENSION-ONLY-RISES-SO-WHOLE-RUN-NEUTRALITY-AND-OSCILLATION-CANNOT-SCORE
- TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS (#1128)

## Related Docs
- docs/systems/faction_contract.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/core/faction_thresholds.py
- src/engine/faction_decision.py
- src/observability/event_shapers.py, src/observability/extraction/faction.py

## Assumptions / Open Questions
- Which data file and loader fit best is decided in the investigation.

## Durable state, lifecycle and clocks
N/A (a static setting, loaded once).

## Problem
A tuning value sits in code.

## Approach
Move it to data through the existing settings path, with no behaviour change.

## Revert Path
One commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
