---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261026-CLI-ENTITIES-FLAG-IS-PARSED-BUT-NEVER-READ
phase: done
date: 2026-10-26
tags: []
---

# TCK-20261026-CLI-ENTITIES-FLAG-IS-PARSED-BUT-NEVER-READ

## Title
Remove the cli --entities flag: it is parsed but never read, and serve has no such flag (#617)

## Status
DONE

## Disposition
DUPLICATE

## Disposition Rationale
Duplicate of the done ticket TCK-20261026-CLI-ENTITIES-FLAG-PARSED-NEVER-READ, landed in #757 (commit 6e3ffea3f). The `cli` parser in `src/cli/entry.py` has no `--entities` argument on origin/main.

From `agent-working/tickets/done/TCK-20261026-CLI-ENTITIES-FLAG-PARSED-NEVER-READ.md` at origin/main (b8ad79791):

```
`cli --entities` is removed and now rejected; #617 closes when the batch PR merges. The ledger, divergence log, docs and the one caller script are in step. Hash-neutrality evidence comes from the batch-level paired run.
```

Never done under this ticket ID: any change of its own.

Owner approval to close: #1093 8067514804 (2026-12-25).

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
#617 (lead-planner ubuntu; README side fixed by #741): `src/cli/entry.py` parses `--entities`, but nothing reads `args.entities`. `serve` has no `--entities` argument, so the old README server example exited 2. The sandbox world sets its own population (24). rpg-planner ruled on 2026-10-26 (#593 issuecomment-6406593752): REMOVE the flag. A real population override would be a world-config feature, not a CLI flag.

## Scope
Drop `--entities` from the cli parser and its help text, and from any docs or tests that pass it. Close #617 when this lands.

## Out of Scope
A population-override feature.

## Acceptance Criteria
- `python -m src cli --help` no longer lists `--entities`; no src, test or doc references remain; cli tests pass.

## Related Tickets
#617; #741.

## Related Docs
README.md (already fixed); docs/observability/how_to_run_simulation.md (check).

## Related Stored Artifacts

## Related Code Areas
src/cli/entry.py

## Assumptions / Open Questions

## Implementation Notes

## Test Summary

## Files Changed
none (closed with no implementation).

## Completion Summary
Closed with no implementation (DUPLICATE), 2026-12-25; see Disposition Rationale.
