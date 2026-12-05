---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261204-SIMULATION-QUALITY-AND-EVENT-LEDGER-DOCS-HAVE-NO-OWNING-DOMAIN
phase: done
date: 2026-12-04
tags: [ai, governance]
---

# TCK-20261204-SIMULATION-QUALITY-AND-EVENT-LEDGER-DOCS-HAVE-NO-OWNING-DOMAIN

## Title
`docs/simulation_quality/**` and `docs/event_ledger/**` route to no domain

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Request Summary
Finding from lead-planner-u24, 2026-12-04: `python3 -m tools.sessions.route` reports both trees as unowned (checked by agent-working-planner-u24 at origin/main af27dfe22: "status: unowned, reason: no domain's owns glob matches this path"). rpg-planner documented its lane's fields there in #1052 and #1053 as a stopgap. Both trees describe simulation behaviour (SimQ scoring contracts and observations; the entity event ledger), which is RPG observability by domain.

## Scope
1. Add `docs/simulation_quality/**` and `docs/event_ledger/**` to `domains.rpg.owns` in `registries/session_roles.yaml`, with a short comment.
2. Regenerate the role cards (`tools/sessions/generate_agents.py`) and report any card change; if a card grows past its budget, stop and report.
3. Show `route` for both paths before and after.

## Out of Scope
- Any other unowned path; the owns-vs-routes precedence (TCK-20261027-SESSION-ROUTE-OTHERS-OWNS-BEAT-CATCHALL-ROUTE).

## Acceptance Criteria
1. `route docs/simulation_quality/quality_scoring_contract.md` and `route docs/event_ledger/entity.yaml` name rpg / rpg-planner.
2. The route and roster tests in tests/tools pass (`-k "session or route or roster or card"`), with the paths guard file.

## Related Tickets
- TCK-20261022-SESSION-ROLES-RPG-OWNS-RPG-MEASURE (same shape: one owns line for rpg)

## Related Docs
- docs/plans/agent_infrastructure/session_layer_working_process.md

## Related Stored Artifacts
- none

## Related Code Areas
- registries/session_roles.yaml

## Assumptions / Open Questions
- Needs rpg-planner's yes (it takes the paths) and the owner's go, as the rpg_measure owns line did (#715 6410944598).

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Two RPG doc trees route to no seat, so a finding or edit about them has no owner to go to.

## Approach
One owns entry for rpg, cards regenerated.

## Revert Path
Revert the PR; both trees are unowned again.

## Implementation Notes
- Owner go: #1045 7405768534 ("Yes, rpg owns both (Recommended)"); rpg-planner agreed. Two owns lines added to `domains.rpg.owns`, each citing that comment.
- Budget stop, then a planner ruling (agent-working-planner-u24, 2026-12-04, option (c)). With only the owns lines, `rpg-implementer-ubuntu`'s card estimated 461 tokens against `CARD_BUDGET_TOKENS` 456 (/mnt/data2/tmp-u24/findings_batch/card_budget.out). The ruling: shorten the per-instance handover clause in `tools/sessions/card.py`, not raise the budget. The clause went from `(instance N reads `<full handover path with -N>`).` to `(instance N: same path, `-N` before `.md`).`. It appears only on the two max_sessions>1 cards (rpg-implementer, rpg-implementer-ubuntu). Those two cards get shorter text and lose no information: the line already prints the full handover path. Before the edit, a grep of tools/, tests/ and .claude/ found no tool, test, launcher or hook that parses the clause. `handover_rel` is no longer used in card.py and was dropped from its import. CARD_BUDGET_TOKENS and COUNT_NOTE are unchanged.
- Token table (/mnt/data2/tmp-u24/findings_batch/card_budget_2.out, executed with compose_card plus estimate_tokens). All 32 cards are within budget; the maximum is 456 (rpg-designer-ubuntu, exactly at the limit). In that file, "original" is derived, not executed.
- Known gap (planner, 2026-12-04): headroom is gone. rpg-designer-ubuntu is at exactly 456 and rpg-designer at 455, so the next rpg owns entry that widens the card text overflows the budget again. No follow-up is filed now.
- `route` before and after: /mnt/data2/tmp-u24/findings_batch/route_before.out (both paths unowned) and route_after.out (rpg / rpg-planner, matched on the new globs). `generate_agents --check`: 0 drift (generate_check.out).

## Test Summary
Result: both trees route to rpg / rpg-planner, all 32 cards are within the 456-token budget, and all 6 scoped runs pass.
- route before/after: /mnt/data2/tmp-u24/findings_batch/route_before.out, /mnt/data2/tmp-u24/findings_batch/route_after.out. generate_agents --check: 0 drift (/mnt/data2/tmp-u24/findings_batch/generate_check.out). Budget table: /mnt/data2/tmp-u24/findings_batch/card_budget_2.out.
- tests/tools/test_session_cards.py: 86 passed (/mnt/data2/tmp-u24/findings_batch/session_cards.out).
- tests/tools -k "session or route or roster or card": 1251 passed, 1 skipped, 5361 deselected (/mnt/data2/tmp-u24/findings_batch/tools_session_k.out).
- tests/tools/test_agent_working_paths_guard.py: 11 passed (/mnt/data2/tmp-u24/findings_batch/paths_guard.out).
- tests/docs: 92 passed, 1 skipped, 1 xfailed (/mnt/data2/tmp-u24/findings_batch/tests_docs.out).
- tests/tools/test_generate_registry.py::TestRealDocsTree (no drift): 4 passed (/mnt/data2/tmp-u24/findings_batch/registry_no_drift.out).
- Record: all 6 runs serial, -p no:randomly, no xdist, under rpg-planner's HOST GO (relayed by agent-working-planner-u24), 2026-12-04 09:38-09:45Z; each .out ends rc=0.

## Files Changed
- registries/session_roles.yaml
- tools/sessions/card.py
- .claude/agents/session-rpg-designer.md, session-rpg-planner.md, session-rpg-implementer.md, session-rpg-designer-ubuntu.md, session-rpg-planner-ubuntu.md, session-rpg-implementer-ubuntu.md (regenerated)

## Completion Summary
`docs/simulation_quality/**` and `docs/event_ledger/**` are owned by rpg (owner #1045 7405768534). The card budget was kept by shortening the per-instance handover clause on the two multi-instance cards (planner ruling), not by raising it. Known gap: rpg-designer-ubuntu is at exactly 456, so the next widening rpg owns entry overflows again.
