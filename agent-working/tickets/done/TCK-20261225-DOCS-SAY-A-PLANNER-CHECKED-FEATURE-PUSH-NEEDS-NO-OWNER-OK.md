---
status: historical
layer: guidelines
authority: P1
audience: agent
ticket_id: TCK-20261225-DOCS-SAY-A-PLANNER-CHECKED-FEATURE-PUSH-NEEDS-NO-OWNER-OK
phase: done
date: 2026-12-25
tags: [governance, claude-md, documentation]
---

# TCK-20261225-DOCS-SAY-A-PLANNER-CHECKED-FEATURE-PUSH-NEEDS-NO-OWNER-OK

## Title
CLAUDE.md and the guides still say a feature-branch push needs the owner

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner decision #1093 8055495132 (2026-12-25), both hosts: a seat may push its own feature branch and open its PR once its planner has checked the exact commit. The standing texts still ask for the owner's word each time, so a seat that follows them waits for nothing.

## Scope
1. CLAUDE.md, "Proactive Tool Use":
   - "Require explicit user opt-in": the `git push` / PR creation row keeps merges, pushes to main and remote-branch deletion, and no longer lists feature-branch pushes and PR creation. The no-game-code merge rule (#1093 7836193209) stays in it.
   - "Always auto-invoke": the CI row drops "the user already authorized".
   - The boundary sentence below the tables, and the headings "CI Failure Triage (read-only follow-up to an already-authorized push ...)" and "PR Lifecycle (once the user has authorized landing a batch)".
2. docs/guides/delivery_process.md: the same two headings and their first sentences, and the line about edits on "an already-user-authorized PR". This page is the one home of the new rule: who checks what before the push (full sha, content, related tests, no secrets or private data because the repo is public), that fix commits on an open PR follow it, that a force push on the seat's own feature branch follows it too (`--force-with-lease`, new commit checked first, never main or another seat's branch; a review of the replaced commits no longer counts; #1093 8055557865), and what stays the owner's. "Never force-push to answer a missing CI run" stays. The other places cite it.
3. docs/guides/cross_session_messages.md: the "authority decision" row and the `push <branch>` choice in the approval comment format, narrowed to pushes to main.
4. docs/plans/agent_infrastructure/session_layer_working_process.md: the lines that keep every push with the owner get the new state in place, one line each. The history sections stay as they are.
5. Links to a renamed heading: search for the old heading texts and correct each one.

## Out of Scope
- agent-working/lead/rules_in_force.md: the ubuntu lead writes that row.
- .claude/settings.json, the session guard and the needs_user lists in registries/session_authority.yaml. No permission changes here, only text.
- Role cards: none of them states the old rule.

## Acceptance Criteria
1. A search for "already authorized", "already-authorized", "user has authorized landing" and "already-user-authorized" in CLAUDE.md and docs/guides finds nothing.
2. The full rule is written once, in delivery_process.md, with the id 8055495132; the other places name the page.
3. Each changed place still says that merges, pushes to main and remote-branch deletion are the owner's, or cites the page that does.
4. A push refused by a permission check is still reported and never routed around (#1093 7933612626).
5. The tests that read these files pass (search tests/ for each file name), and the docs check finds no broken link.

## Related Tickets
TCK-20261224-SEARCH-FIRST-RULE-EXEMPTS-A-KNOWN-FILE (may touch CLAUDE.md too; same PR if both are ready)

## Related Docs
CLAUDE.md, docs/guides/delivery_process.md, docs/guides/cross_session_messages.md, docs/plans/agent_infrastructure/session_layer_working_process.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
Text only.

## Assumptions / Open Questions
- CLAUDE.md is the owner's file. The owner said yes to its part on 2026-12-25 (#1093 8055578478), for the push and PR-opening wording only. Show no other CLAUDE.md change in this ticket.
- Force pushes: settled by #1093 8055557865, which corrects 8055495132. The 2026-10-06 own-branch rule stands, so the guard and registries/session_authority.yaml already match.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Four texts still send each feature-branch push to the owner, which the owner has ended.

## Approach
Write the rule once in delivery_process.md and make the other places cite it.

## Revert Path
Revert the commit.

## Implementation Notes
- The rule is written once, as "Who may push" in delivery_process.md, under "PR Lifecycle". CLAUDE.md, cross_session_messages.md and the session-layer plan name it.
- CLAUDE.md: only the lines on pushes and opening PRs changed, on the owner's yes in #1093 8055578478 (read before the edit).
- No link pointed to the two old headings, so scope item 5 needed no edit.
- Left alone: docs/assets/session_handoff/asset-implementer.md still says a push needs the user's own answer. It belongs to asset-planner, and agent-working-planner-u24 tells that owner.

## Test Summary
- A search for the four old phrases in CLAUDE.md and docs/guides finds nothing.
- Tests that read these files: 29 files under tests/tools, 1482 passed, 0 failed, on 82339816de68c65ecbad30782b716613835984f1 (light runner, run by agent-working-planner-u24). Only agent-working files changed after that commit.
- The file list came from `grep -lE "CLAUDE.md|delivery_process|cross_session_messages|session_layer_working_process" tests/tools/*.py`.
- tests/docs was not run on this host: the light runner refuses it, and the host queue was full of measure jobs. CI runs it on the PR.

## Files Changed
- CLAUDE.md
- docs/guides/delivery_process.md
- docs/guides/cross_session_messages.md
- docs/plans/agent_infrastructure/session_layer_working_process.md

## Completion Summary
The standing texts now say that a seat pushes its own feature branch and opens its PR once its planner has checked the exact commit. Merges, pushes to main and deleting remote branches stay the owner's.
