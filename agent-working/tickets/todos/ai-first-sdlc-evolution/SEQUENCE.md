# Implementation Sequence: ai-first-sdlc-evolution

Epic `TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION`, filed by agent-working-planner on dispatch from agent-working-designer, 2026-10-31. Plan: `docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md`, section 38 for dependencies. Owner decisions: #715 6529263880.

## Order

1. TCK-20261031-SDLC-PLAN-DOCUMENTS-LAND: first PR, docs only. Everything below cites these files.
2. TCK-20261031-SDLC-E6B-THROWAWAY-REPO-GITHUB-BEHAVIOURS: the owner creates the machine account and repo first, as its own ask. First among the authority work, because OD-3's M1 depends on it.
3. Parallel after 1:
   - TCK-20261031-SDLC-HAND-PATH-OFFICIAL-AND-BASELINES-FROZEN (Phase 0)
   - TCK-20261031-SDLC-RULESET-EXPORT-AND-LOGIN-ASSUMPTION-INVENTORY (read-only)
   - TCK-20261031-SDLC-R0-INVENTORY-AND-BASELINE-TAGS (tag push has its own ask)
   - TCK-20261031-SDLC-GUARD-PAYLOADS-AND-SECRET-REDACTION
   - TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY (Phase 5, independent)
4. BLOCKED, each with its own owner ask:
   - TCK-20261031-SDLC-MACHINE-USER-AND-OWNER-CREDENTIAL-REMOVAL
   - TCK-20261031-SDLC-RULESET-M1-AND-TAG-PROTECTION

## Rescoped 2026-11-15 (owner, #715 6889309909, 6889318166)

Done: TCK-20261031-SDLC-PLAN-DOCUMENTS-LAND (#794); TCK-20261031-SDLC-HAND-PATH-OFFICIAL-AND-BASELINES-FROZEN, TCK-20261031-SDLC-RULESET-EXPORT-AND-LOGIN-ASSUMPTION-INVENTORY and TCK-20261031-SDLC-R0-INVENTORY-AND-BASELINE-TAGS (#796); TCK-20261031-SDLC-GUARD-PAYLOADS-AND-SECRET-REDACTION and TCK-20261031-SDLC-PLAN-REVIEW-FIXES-AND-EVIDENCE (#800). The live order from here, after the ticket view epic (P3c and the backlog view) lands:

1. TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY (Phase 5). Its 11-15 recheck is in the ticket.
2. TCK-20261115-SDLC-BASELINE-TAG-RULESET. DONE 2026-11-16: the owner applied ruleset 27374064 (#715 6917273988).
3. agent-working-designer brings OD-4, OD-5, OD-6, OD-11, OD-12 and OD-13 to the owner. Phases 2-4 are cut after the owner decides.

Deferred, out of live scope until the owner reopens them:
- TCK-20261031-SDLC-MACHINE-USER-AND-OWNER-CREDENTIAL-REMOVAL;
- TCK-20261031-SDLC-E6B-THROWAWAY-REPO-GITHUB-BEHAVIOURS;
- TCK-20261031-SDLC-RULESET-M1-AND-TAG-PROTECTION (the M1 part);
- R1-R5.

## Phases 2 and 3 filed 2026-11-16 (owner OD decisions, #715 6910853925)

Filing only. Dispatch is a separate owner go. Phase 1 is deferred, so "required" means required by owner practice.

**2026-12-17:** owner go #1093 7799179209 (proceed if M1-safe) and priority 7799232948. Item 2 was handed to ubuntu agent-working-planner by u24 (#634 7799226672) and dispatched to agent-working-implementer; the ticket is now in inprogress/.

**2026-12-01:** the owner approved dispatch of item 1 only, to u24 (#715 7300145763); ubuntu released its claim on 1 and 2 (#634 7300295764). Item 2 is unclaimed and needs its own go.

Dispatch order:
1. TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB (Phase 2, P2), first. It is report-only and covers the three OD-4 layers, the test-scope floor line and the OD-12 two-PR detection line. It also runs the E1-replay over 50 merged closing PRs, counting the pipeline-only checks each hand close lacked.
2. TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS (Phase 3, P2), after 1. Its E5 (AC4) is deferred to TCK-20261217-SDLC-E5-CLOSURE-CHAIN-RECONSTRUCTION-OVER-TEN-CLOSES, which runs once 10 closes made after it are on main (u24 plan review #634 7799468745). It depends on 1 only through close-check condition 6, which it switches on. It covers L1, L2 and L3 (OD-11), plus E5.

Independent, any time:
- TCK-20261116-SDLC-WORK-CLOSE-CLI (Phase 2, P3): the one-step close command. Its CLAUDE.md pointer needs the owner's direct OK.
- TCK-20261116-SDLC-ATTRIBUTION-FIELDS-AND-COORDINATION-METRICS (Phase 3, P3): tool-call and work-item ids, provenance labels, SessionEnd, and coordination metrics.
- TCK-20261116-SDLC-CODEX-TRACK-MARKED-LEGACY (OD-6, hotfix): marks the track as legacy support, and splits the CI lane only if it also runs tests/agent_orchestration.

## Docs-truth track filed 2026-11-16 (owner #715 6911224913, 6911534263; plan "Docs-truth track")

Filing only, all P3 and behind RPG (#715 6911759453). Dispatch is a separate owner go. Order:
1. TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY and TCK-20261116-DOC-CLASSIFICATION-LIST have no prerequisite.
2. In rpg's lane, filed by rpg-planner-ubuntu: TCK-20261116-THREE-PARITY-ROWS-CITE-A-TEST-THAT-DOES-NOT-EXIST, then TCK-20261116-PARITY-TEST-PATH-BECOMES-A-LIST (also gated on rpg-planner (u24)'s yes on the schema shape); and TCK-20261116-BRAINSTORM-DOCUMENTS-WITHOUT-A-STATUS-GET-ONE, after the classification list.
3. TCK-20261116-PARITY-NEW-ROW-TEST-PATH-RATCHET-REPORT-ONLY, after TCK-20261116-PARITY-TEST-PATH-BECOMES-A-LIST.
4. TCK-20261116-CHANGED-CODE-CHECK-REPORT-ONLY-WITH-PROOF-ESCAPE and TCK-20261116-FRESHNESS-STAMPS-REPORT-ONLY, after the resolver has run clean.

Already filed elsewhere: the knowledge-gateway docs move, TCK-20261116-THIRTEEN-DEAD-KNOWLEDGE-GATEWAY-DOCS-MOVE-TO-THE-ARCHIVE, in rpg's lane. Search ranking is Phase 5 item 2 in TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY. The prose-reading sample is held: `agent-working/stored_artifacts/sdlc-decisions/prose_sample_draw_and_protocol.md`.

## Agent-practice decisions filed 2026-11-16 (owner #715 6913007039: 1A, 2A, 3A)

Filing only, all P3 and behind RPG. Dispatch is a separate owner go.
- TCK-20261116-WORKAROUND-FLAG-REPORT-ONLY (1A): its function is independent, and its close-check line waits on the gate job.
- 2A is an amendment to TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY: comment and docstring pointers, scope item 5 and AC5.
- TCK-20261116-READ-COUNTER-FOR-PROCESS-DOCUMENTS (3A): independent. It runs 2-4 weeks before any decision.

## Not cut yet

- Phase 4: OD-5 is decided (#715 6911091662): option A with both conditions. TCK-20261116-SDLC-RETIRE-PIPELINE-WORKFLOWS is filed BLOCKED. Its gate: the close check has run 2 weeks carrying the test-scope floor line and the architecture-verdict line (the clock starts on the first day it carries both), Phase 3 has landed, and the R0 tags cover the files. Dispatch then needs an owner go.
- R1 stays deferred.

## Closed without being built, 2026-12-25 (owner, #1093 8067514804)

The lists above are history for these tickets; each one gives its reason in tickets/done/.
- The machine account group, deferred since 2026-11-15: TCK-20261031-SDLC-MACHINE-USER-AND-OWNER-CREDENTIAL-REMOVAL, TCK-20261031-SDLC-E6B-THROWAWAY-REPO-GITHUB-BEHAVIOURS, TCK-20261031-SDLC-RULESET-M1-AND-TAG-PROTECTION.
- Not worth their cost: TCK-20261116-CHANGED-CODE-CHECK-REPORT-ONLY-WITH-PROOF-ESCAPE, TCK-20261116-FRESHNESS-STAMPS-REPORT-ONLY, TCK-20261116-PARITY-NEW-ROW-TEST-PATH-RATCHET-REPORT-ONLY, TCK-20261116-READ-COUNTER-FOR-PROCESS-DOCUMENTS, TCK-20261116-SDLC-ATTRIBUTION-FIELDS-AND-COORDINATION-METRICS, TCK-20261116-SDLC-CODEX-TRACK-MARKED-LEGACY, TCK-20261116-WORKAROUND-FLAG-REPORT-ONLY.
- Done another way: TCK-20261116-SDLC-WORK-CLOSE-CLI.

Still open: TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY, TCK-20261217-SDLC-E5-CLOSURE-CHAIN-RECONSTRUCTION-OVER-TEN-CLOSES, TCK-20261116-SDLC-RETIRE-PIPELINE-WORKFLOWS.

## Rules

- No credential or ruleset change runs without its own owner ask, by ticket.
- Credential details stay out of committed files, tickets and public comments (#715 6528807751).
- Pushes, tags and merges are the owner's yes, through lead-planner.
