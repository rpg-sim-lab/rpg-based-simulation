---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-ARTIFACTS-ONE-LOCATION
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-ARTIFACTS-ONE-LOCATION

## Title
R11: staging artifacts are moved to stored_artifacts at close: keep them in one stable location per ticket

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Retire row of owner #1093 7884291197 (bundle 2); follows the owner's 7-step retirement contract: cost, replacement + source, proof normal + failure, parallel run where practical, nothing required lost, retire, tested rollback. Filed by agent-working-planner-u24.

## Scope
Artifacts (plan, investigation, test_plan) stay in one stable per-ticket location; done-checker (agent + done_checker_static) reads that location with the same completeness, validity and integrity checks; the existing move script stays as the rollback; tools that read stored_artifacts/ read both locations during the parallel period.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. done-checker checks unchanged in strength (same conditions, same failures on a planted missing/invalid artifact). 2. Readers (search index, registry, PR render) find artifacts in the new location. 3. Move script still works (rollback test). 4. Parallel period: both locations accepted, recorded.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261220-ARTIFACTS-ONE-LOCATION/`

## Related Code Areas
tools/gate_checks/done_checker_static.py, .claude/agents/done-checker.md (KEEP OFF list check: ask the ubuntu planner via the lead if it owns that card), tools/delivery/, tests/tools/

## Assumptions / Open Questions
CLAUDE.md wording for this row goes in TCK-20261220-CLAUDE-MD-RETIRE-WORDING (one owner diff), not here.

## Durable state, lifecycle and clocks
Artifacts persist in one directory per ticket; lifecycle unchanged except the move.

## Problem
A move step + checks + 'written at close' rule per standard close; 5 STAGING tickets.

## Approach
Point done-checker and readers at one location.

## Revert Path
Revert; run the move script for tickets closed meanwhile.

## Implementation Notes
Hand-orchestrated. The stable folder is `stored_artifacts/<ticket>/`: artifacts written there never move, and no reader
of closed tickets changes. `staging_artifacts/<ticket>/` is read first while it exists (parallel period, recorded here
and in `delivery_process.md`). Writers are not switched: that follows the owner's `CLAUDE.md` wording. There is no
standalone move script; the rollback test covers the staging-then-move close. `done-checker.md` is under
`.claude/agents/**`, which agent-working owns. This ticket's own artifacts follow the current `CLAUDE.md` rule (staging).

Review change (planner): stored files of an earlier closure no longer satisfy `staging_artifacts_complete`. That
condition is report-only, before and after this ticket, so the old flow warned and did not block; this restores the
warning. `frontmatter_valid`, which blocks, is unchanged.

AC2, what the readers do with an open ticket whose artifacts sit in `stored_artifacts/`
(`test_the_readers_see_an_open_tickets_stored_artifacts`):
- Registry: the open ticket's entry lists the files under `artifact_files`.
- Search index: `investigation.md` is indexed with the ticket id and source type `investigation`.
- PR render: the root-cause text is read from it.
Effect of indexing open drafts: a search can return an unfinished investigation beside closed ones, and the result
carries no open or closed mark. Under staging the draft was not indexed.

For TCK-20261220-CLAUDE-MD-RETIRE-WORDING: the `.claude/settings.json` sidecar reminder matches `staging_artifacts/`
paths and not `stored_artifacts/`.

## Test Summary
Light runs (`tests/tools` only): the 33 files naming a changed file, 1020 passed. Other directories: CI.

## Files Changed
- `tools/agent_working_paths.py`
- `tools/gate_checks/done_checker_static.py`
- `tools/gate_checks/gate_cli.py`
- `.claude/agents/done-checker.md`
- `docs/guides/delivery_process.md`
- `tests/tools/test_ticket_artifacts_location.py`

## Completion Summary
The done checker and the plan gate accept a ticket's artifacts written straight into `stored_artifacts/<ticket>/`, which
never move; `staging_artifacts/` is still read while it exists. A reopened ticket must change a stored file. Left for
TCK-20261220-CLAUDE-MD-RETIRE-WORDING: switching the writers (cards, workflows, skills, `CLAUDE.md`) and the settings
sidecar reminder. CI has not run on this branch.

Open: `docs/engine/contracts/context_packet_contract.md` (section 6, owned by rpg) records that in-progress artifacts
stay out of the registry because they sit in `staging_artifacts/`. A writer that uses `stored_artifacts/` early is
listed in the registry's `artifact_files` and its investigation is indexed, against that section's reason (d). Not
edited here; raised to the planner. It takes effect when the writers switch.

