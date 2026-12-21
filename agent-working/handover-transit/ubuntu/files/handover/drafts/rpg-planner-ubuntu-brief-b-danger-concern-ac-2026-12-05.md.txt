# Draft by rpg-planner-ubuntu, 2026-12-05, for rpg-implementer-ubuntu to commit on rpg-ubuntu-cognition-divergence-episode (single writer), ONLY after the owner's yes on the Brief B package

File: agent-working/tickets/todos/TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS.md (blob sha256 ee8312fc700eff0a6bcd998aefab732d3d9075362873e2886dfc231b96b7a241, the same on origin/main and f70c0a799).

Written on rpg-planner's behalf per #1045 7441625200, with the AC wording verbatim from that comment.

## Edit 1: Acceptance Criteria (lines 44-46)

BEFORE (lines 44-47):
```
## Acceptance Criteria
- A danger concern has a defined end (decay or removal), with a test.
- The counts are reported.

```

AFTER:
```
## Acceptance Criteria
- A danger concern has a defined end (decay or removal), with a test.
- The counts are reported.
- After the end rule lands, re-read COGNITION on simq_routing s42 500t and 1000t and urban_political s123 500t. If they are back to no-data, retire the known-red entries; if not, report the remaining acted_against_top_danger episodes to rpg-planner before any re-anchor. (Added 2026-12-05 by rpg-planner-ubuntu on rpg-planner's behalf, #1045 7441625200; this ticket owns the three COGNITION grade-stability known reds in tools/test_architecture/slow_known_reds.yaml, moved from TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK, expiring 2026-12-31.)

```

No other line of the ticket changes. Frontmatter, Status (OPEN) and location (todos/) stay as they are.
