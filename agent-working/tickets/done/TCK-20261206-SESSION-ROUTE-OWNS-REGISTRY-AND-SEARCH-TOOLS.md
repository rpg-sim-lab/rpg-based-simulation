---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261206-SESSION-ROUTE-OWNS-REGISTRY-AND-SEARCH-TOOLS
phase: done
date: 2026-12-06
tags: [ai, governance]
---

# TCK-20261206-SESSION-ROUTE-OWNS-REGISTRY-AND-SEARCH-TOOLS

## Title
The session route gives agent-working the registry loader and its two tool readers

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
The lead's ruling at #1045 7460363092 (D1): `tools/registry_cache.py`, `tools/registry_query.py` and `tools/hybrid_retrieval.py` were `unowned` by `python3 -m tools.sessions.route` on 27ebb86b8; they are registry and search process tooling, so agent-working takes them under the tools/** route. Making that durable in the route config is agent-working's follow-up.

## Scope
Add the three paths to agent-working's `owns` in `registries/session_roles.yaml` (exact paths, not a broad glob), regenerate the session cards if the generator requires it, and pin with a route test that each resolves to agent-working.

## Out of Scope
- Other unowned paths (config/execution_census, config/rendering, agent-working/stored_artifacts): their own ruling.

## Acceptance Criteria
1. `route` reports agent-working for all three paths.
2. A test in the session-route tests pins it.
3. No other path's owner changes (route diff over the tree before and after, or the existing card tests).

## Related Tickets
- TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS
- TCK-20261019-SESSION-ROLES-OWN-UNOWNED-SEMGREP-PATHS (same pattern)

## Related Docs
- docs/guidelines/session_roles/

## Related Stored Artifacts
None.

## Related Code Areas
- registries/session_roles.yaml
- tools/sessions/route.py
- tools/sessions/card.py
- .claude/agents/

## Assumptions / Open Questions
- The card budget may need the "(N files: a count)" form, as other owns lists use.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Three tool files have no owning seat, so findings and reviews on them have no route.

## Approach
Three exact paths in the owns list plus a pin test.

## Revert Path
Revert the PR; the three paths are unowned again.

## Implementation Notes
Three exact paths added to agent-working's `owns` in `registries/session_roles.yaml` (comment cites the lead's ruling, #1045 7460363092); no `tools/**` glob. The six agent-working cards were regenerated. Commit 56da9716b.

## Test Summary
Under rpg-planner's HOST GO (run1, 2026-12-07 02:59-03:03Z, `-n 1`, one file per pytest): `tests/tools/test_session_route.py` 25 passed (two new pin tests: the three paths resolve to agent-working, and no sibling path gained an owner), and every other `tests/tools/test_session_*.py` file passed, including the card, card-citation and generator tests.

## Files Changed
- registries/session_roles.yaml
- .claude/agents/session-agent-working-designer.md
- .claude/agents/session-agent-working-designer-u24.md
- .claude/agents/session-agent-working-planner.md
- .claude/agents/session-agent-working-planner-u24.md
- .claude/agents/session-agent-working-implementer.md
- .claude/agents/session-agent-working-implementer-u24.md
- tests/tools/test_session_route.py

## Completion Summary
agent-working now owns `tools/registry_cache.py`, `tools/registry_query.py` and `tools/hybrid_retrieval.py`. AC1 and AC2: the pin tests. AC3: the pin test and the card tests above; no whole-tree before/after route diff was produced.

Known gaps: the other unowned paths named in Out of Scope stay unowned.
