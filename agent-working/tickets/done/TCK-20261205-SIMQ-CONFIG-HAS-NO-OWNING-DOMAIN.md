---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261205-SIMQ-CONFIG-HAS-NO-OWNING-DOMAIN
phase: done
date: 2026-12-05
tags: [ai, governance]
---

# TCK-20261205-SIMQ-CONFIG-HAS-NO-OWNING-DOMAIN

## Title
`config/simulation_quality/**` (SimQ scoring weights and profiles) routes to no domain

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Finding from lead-planner-u24, 2026-12-05: rpg-planner-ubuntu hit an unowned `config/simulation_quality/scoring_weights.yaml` on TCK-20261117 (#1045 7438125945, Q3). Checked by agent-working-planner-u24 at origin/main (executed): `route` says "unowned, no domain's owns glob matches", and no domain in `registries/session_roles.yaml` names `config/` at all. The tree holds 27 files (scoring_weights and 22 profiles). Proposed by the lead: `config/simulation_quality/**` -> rpg (SimQ is RPG observability; `src/simulation_quality` and, since #1057, `docs/simulation_quality/**` are rpg's), with weight changes going to the owner as value changes.

## Scope
1. Add `config/simulation_quality/**` to `domains.rpg.owns` with a comment citing the owner's go.
2. Regenerate the role cards. **Card budget:** after #1057, rpg-designer-ubuntu is at exactly 456 tokens and rpg-designer at 455 (TCK-20261204-SIMULATION-QUALITY-AND-EVENT-LEDGER-DOCS-HAVE-NO-OWNING-DOMAIN known gap), so a new owns entry overflows. Budget history (git log -G, tools/sessions/card.py): 400 (#314) -> 415 (#701) -> 440 (d64a460d5) -> 460 (#716), all 2026-10-21/22, then 456 (3cf79fa05, compaction). A further raise would be a repeat, so **compaction first** (planner ruling, agent-working's card.py): shorten card composition without dropping any glob, path or rule, until every rpg card has at least 10 tokens of headroom with the new line. Report the token table before and after for every changed card. If compaction cannot reach that, stop and report; a raise then goes to the owner as its own ask naming a retiring ticket.
3. Show `route` for the path before and after.

## Out of Scope
- `config/execution_census/**`, `config/rendering/**` and `config/` root files, also unowned (listed for a later roster pass).
- `agent-working/stored_artifacts/**`, also unowned (noted 12-04).
- Who approves SimQ weight changes (a process rule for rpg-planner and the owner, not routing).

## Acceptance Criteria
1. `route config/simulation_quality/scoring_weights.yaml` names rpg / rpg-planner.
2. All cards within budget; `generate_agents --check` 0 drift; route/roster/card tests and the paths guard pass.

## Related Tickets
- TCK-20261204-SIMULATION-QUALITY-AND-EVENT-LEDGER-DOCS-HAVE-NO-OWNING-DOMAIN (same shape; its card-headroom gap applies here)

## Related Docs
- docs/plans/agent_infrastructure/session_layer_working_process.md

## Related Stored Artifacts
- none

## Related Code Areas
- registries/session_roles.yaml
- tools/sessions/card.py (compaction)

## Assumptions / Open Questions
- rpg-planner: yes (2026-12-05). Its rule goes in the owns-line comment: weight, band or profile VALUE changes go to the owner via the lead, never a planner ruling; structural edits with no value change are rpg-planner's call.
- Needs the owner's go for the owns line (asked via lead-planner-u24, 2026-12-05).

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
SimQ's config tree routes to no seat, so a question or edit about scoring weights has no owner.

## Approach
One rpg owns entry; card-text compaction keeps the budget, with no raise.

## Revert Path
Revert the PR.

## Implementation Notes
- Owner go #1045 7438352062 ("Yes, rpg owns it (Recommended)"); rpg-planner's yes relayed by agent-working-planner-u24. The owns line's comment carries rpg-planner's rule: a weight, band or profile VALUE change goes to the owner via the lead, never a planner ruling; no-value edits are rpg-planner's call.
- `route config/simulation_quality/scoring_weights.yaml`: before unowned (/mnt/data2/tmp-u24/simq_config/route_before.out), after rpg / rpg-planner matched on `config/simulation_quality/**` (/mnt/data2/tmp-u24/simq_config/route_after.out).
- Card budget, no raise (planner ruling): the owns line alone put all 6 rpg cards over 456 (worst 464). Compaction in tools/sessions/card.py, dropping no glob, path or rule, reviewed and approved by agent-working-planner-u24 before commit:
  - `_fold_card_globs` (card-only, after the unchanged `_compact_globs`): entries sharing a first segment with a brace group nest; whole trees without braces fold into one `{a,b}/**` entry; each step only when shorter.
  - "Route elsewhere:" -> "Routes:"; COUNT_NOTE -> "counts; see `route`"; card sections joined with one newline.
  - Proof: for all 32 roles, owns and route globs brace-expanded from the card text equal the roster's globs exactly (/mnt/data2/tmp-u24/simq_config/no_glob_dropped.out, 0 mismatches); now a parametrized test in tests/tools/test_session_cards.py.
  - Committed in two steps that each pass the budget: compaction first (max 445, `generate_agents --check` 0 drift, /mnt/data2/tmp-u24/simq_config/generate_check_c1.out), then the owns line (max 446, 0 drift, /mnt/data2/tmp-u24/simq_config/generate_check_c2.out).
- Token table (/mnt/data2/tmp-u24/simq_config/card_budget_table.out; main+#1057 | owns line only | final): rpg-designer 455|464|445, rpg-planner 450|459|440, rpg-implementer 452|460|442, rpg-designer-ubuntu 456|464|446, rpg-planner-ubuntu 453|461|443, rpg-implementer-ubuntu 454|463|444. Every rpg card has >= 10 tokens of headroom (worst 10); every other card shrank 3-10 tokens.
- The host run on 42f4ce561 (2026-12-05 13:33-13:41Z) went red on test_session_cards.py::test_the_note_appears_only_when_it_pays_for_itself. The test was vacuous before this change: it looked for "(N files", which matched the old note text itself ("(N files: a count; ...)"), so it could not fail. With the shorter note every noted card failed. Fixed (agent-working-planner-u24 approved; a test fix, not an owner ask, listed in the S10 as such): it now requires a real `(\d+ files)` count entry wherever the note appears, composes each card once, and has a control that fails on a synthetic card with the note and no entry. The rule holds on all 32 cards (16 carry the note, all with an entry).

## Test Summary
Executed on the host, rpg-planner's slots:
- 42f4ce561 (2026-12-05 13:33:44-13:41:21Z, busy_gate v2 rc 0 from a clean launch line): tests/tools/test_session_cards.py 1 failed, 118 passed; tests/tools -k "session or route or roster or card" 1 failed, 1287 passed, 1 skipped (same single test); tests/tools/test_agent_working_paths_guard.py 11 passed; `generate_agents --check` 0 drift. The red was the vacuous count-note test (Implementation Notes).
- f4bf6d93b (13:42:33-35Z, busy_gate v4 rc 0): tests/tools/test_session_cards.py 119 passed, rc 0.
- Outs: /mnt/data2/tmp-u24/simq_config/t1_session_cards.out, t2_tools_k.out, t3_paths_guard.out, t4_generate_check.out, t1_session_cards_rerun.out.
- Not run under pytest: the token table, no-glob-dropped proof and route before/after (executed scripts, outs cited in Implementation Notes).

## Files Changed
- registries/session_roles.yaml (domains.rpg.owns: `config/simulation_quality/**` with the owner and rpg-planner rule comment)
- tools/sessions/card.py (`_fold_card_globs`, `_split_top`, "Routes:" label, shorter COUNT_NOTE, one newline between card sections)
- tests/tools/test_session_cards.py (folding unit test, no-glob-dropped test over every role, count-note test fixed and given a control)
- .claude/agents/session-*.md (all 32 cards regenerated)
- agent-working/tickets/done/TCK-20261205-SIMQ-CONFIG-HAS-NO-OWNING-DOMAIN.md
- docs/REGISTRY.yaml (regenerated)

## Completion Summary
`route config/simulation_quality/scoring_weights.yaml` now names rpg / rpg-planner (was unowned), with rpg-planner's rule in the owns-line comment: a weight, band or profile VALUE change goes to the owner via the lead; no-value edits are rpg-planner's call. CARD_BUDGET_TOKENS stays 456: card-text compaction (no glob, path or rule dropped, proven for all 32 roles) brings the worst card to 446, every rpg card with >= 10 tokens of headroom. Known gap: the count-note test had been vacuous since it was written; it now checks a real count entry. Filed on agent-working-planner-u24's branch e01f7f934 under todos/; this PR carries only the done/ copy, and that branch's todos copy stays off this PR. Out of scope, still unowned: config/execution_census/**, config/rendering/**, config/ root files, agent-working/stored_artifacts/**.
