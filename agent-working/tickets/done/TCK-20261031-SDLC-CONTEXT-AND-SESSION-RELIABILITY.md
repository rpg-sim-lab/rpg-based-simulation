---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY
phase: done
date: 2026-10-31
tags: [ai, governance, delivery]
---

# TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY

## Title
Agents can trust the freshness and authority of search, graph and handover context.

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Phase 5 (plan section 39). It needs no owner decision, is independent of the other phases, and can run in parallel.

Owner decision 2026-11-15 (#715 6889309909, 6889318166): this is the epic's next ticket, dispatched to the agent-working seats after the ticket view epic (P3c and the backlog view) lands.

## Scope
1. ~~Fix the search staleness root; the stale flag is correct in worktrees.~~ Split out on 2026-11-15 as TCK-20261115-SEARCH-STALE-FLAG-CHECKS-THE-INDEXED-CHECKOUT, the owner's vehicle for the native implement-ticket run (#715 6889489078).
2. Add an authority field and history down-weighting. Owner decision (#715 6911224913, Q2): historical plans and status-less `docs/brainstorm` documents rank lower in default search but stay searchable, and brainstorm documents get a status first (TCK-20261116-DOC-CLASSIFICATION-LIST supplies the list; the status edit is rpg-planner's).
3. Mark branch content as not indexed.
4. Rebuild the graph on a schedule and print its build SHA.
5. A handover header and a write-time cap.
6. A canonical session path to fix the memory split.
7. Provenance labels on injected content.
8. Run E3 (plan section 45) and report.

## Out of Scope
- Search engine replacement.
- Editing the user's memory content.
- Thresholds the plan leaves to the owner: propose after the baseline; do not set them.

## Acceptance Criteria
1. ~~The stale flag is correct in worktrees, with a test.~~ Moved to TCK-20261115-SEARCH-STALE-FLAG-CHECKS-THE-INDEXED-CHECKOUT.
2. E3 baseline and after-numbers are recorded over 20 authority queries; the owner sets the share.
3. No handover over the cap without a write-time warning.
4. `tests/tools/` passes in a lead slot.
5. Historical plans and status-less brainstorm documents rank below current documents in default `search_docs`, and a query that asks for one of them by name still returns it. A test with a fixture shows both.

## Related Tickets
- TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION

## Related Docs
- docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md
- docs/plans/agent_infrastructure/AI_FIRST_SDLC_DECISION_SUMMARY.md

## Related Stored Artifacts
- none

## Related Code Areas
- tools/knowledge_search.py, tools/search_mcp.py, tools/hybrid_retrieval.py
- tools/sessions/session_start_hook.py, tools/graphify_*

## Assumptions / Open Questions
- Owner condition #715 6528807751: credential details from either host stay out of committed files, tickets and public comments unless a decision needs them; they go to the owner directly.
- No credential or ruleset change is authorised by the epic; each gets its own owner ask, by ticket.
- Undecided, and not to be written as decided: OD-4 to OD-9, OD-11 to OD-13, OD-16 to OD-21.
- Recheck against main 0f1c35206 (agent-working-planner, 2026-11-15), before dispatch. Scope items as filed:
  1. **Done (2026-11-16 update).** Split to TCK-20261115-SEARCH-STALE-FLAG-CHECKS-THE-INDEXED-CHECKOUT and merged in #929 (dc2f4c07e): `index_staleness` now derives the corpus root from the index's own path. A `search_docs` server started before the merge still runs the old code and still reports the false `changed: 5683` until it restarts.
  2. **Partly there.** `tools/hybrid_retrieval.py` already resolves authority and freshness from the registry, as an opt-in pre-fusion filter. `search_docs` doesn't use it, and there is no history down-weighting.
  3. **Partly overtaken by #888.** Worktree sessions read main's index, so branch content is not indexed by construction, but nothing tells the reader so.
  4. **Open.** The worktree link to the shared graph exists (`tools/graphify_link.py`, #506) and so does pruning. There is no scheduled rebuild, and no build SHA is printed.
  5. **Open as filed.** `tools/sessions/session_start_hook.py` cuts a note over `HANDOVER_CAP_CHARS` (8000) and warns at read time. There is no header and no write-time warning.
  6. **Open, and on both hosts.** On ubuntu, auto-memory has two directories, one for each spelling of the path (`/home/vboxuser/Work` is a symlink to `/data/vboxuser/Work`). The audit found the same split on u24.
  7. **Open.** No provenance label or size cap on injected content was found, beyond the harness's own wrapper on cross-session messages.
  8. **Not started.** E3 has not run.

- Recheck against main 3699fa408 (agent-working-planner-u24, 2026-12-17), on the owner's go to proceed (#1093 7799179209). Overlap with the seat tickets:
  - SEAT-START-CONTEXT (TCK-20261215-..., in progress) cuts CLAUDE.md and the agent-type list. It touches none of items 2-8.
  - SEAT-NOTES (done) gave handovers a template with a header (seat, updated, reconciled-against line). Item 5's header is done. The write-time cap warning is still open: `session_start_hook.py` warns only at read time.
  - Items 2, 3, 4, 6, 7 and 8 are unchanged from the 11-15 recheck. Item 6 is still split on u24: `~/.claude/projects/` holds both `-home-u24desktop-Working-rpg-based-simulation` and `-mnt-data-Working-rpg-based-simulation`.
  - Item 2's brainstorm part needs TCK-20261116-DOC-CLASSIFICATION-LIST's list first; the history down-weighting part does not.
- M1-safe conditions for this dispatch (#1093 7799179209): AC4's `tests/tools/` runs on GitHub CI (owner 7678196033), not on the host. A scheduled graph rebuild (item 4) checks busy_gate and skips while an RPG measurement holds the host. No edits under src/, docs/mechanics, docs/engine or the parity ledger. Any CLAUDE.md text is its own owner ask.
- Item 6 (lead, 2026-12-17): any move, merge or delete under `~/.claude/projects/*/memory` is a data change outside the repo and holds every seat's memory. Read-only analysis is allowed; any change is an owner ask via lead-planner-u24 with the exact file list, before anything touches those directories.
- PARKED item 7 (owner priority #1093 7799232948: process first; privacy and guardrail work later). Provenance labels on injected content (the plan's context-layer rule 6, "injected blocks carry a source label and an age; GitHub text is marked external") is an untrusted-content guardrail, not process work. It is out of this dispatch, and so is AC wording that depends on it. Items 2-6 and 8 stay.

## Problem
Search, the shared graph and handover notes gave no sign when their content was historical, not indexed, stale or cut.

## Approach
Rank history below current documents, flag an unindexed checkout, rebuild the graph on a timer and print its build, warn at write time on an over-cap note.

## Revert Path
Revert the merge commit; no data or schema change.

## Implementation Notes
Built on branch agent-working-context-session-reliability from plan.md, with planner rulings R1-R5 (12-17).
- Item 2: a doc_id counts once per channel; then history keeps half its score (`DOWNWEIGHT_FACTOR`). The wider reading (done tickets, investigations, working-log rows) is `DOWNWEIGHT_WIDER_HISTORY`, off (R1). A query names a document by id, path, or every non-numeric word of its file name, so a one-word file name (`kernel.md`) is named by any query using that word.
- Item 2, lexical-only rows: the row shown for a repeated doc_id is still the first one stored, not the best-scoring one; only the score counts once.
- Item 3: `not_indexed` is added when the server's checkout does not own the index.
- Item 4: `tools/sessions/graph_rebuild.py` with systemd templates (R2: the owner installs; no seat does). A missing gate file skips the run. `MemoryMax=4G` in the unit, from the measured rebuild.
- Item 5: the cap is `HANDOVER_CAP_CHARS` in `tools/handover_home.py` (unowned), shared by SessionStart and the write-time warning.
- Item 6: code and one doc line only. Nothing under `~/.claude/projects` was touched.
- Not edited: `docs/engine/contracts/context_packet_contract.md` cites line numbers in `tools/hybrid_retrieval.py` that this change moves, and `docs/parity_ledger/infrastructure.yaml` cites the same file by line; this dispatch excludes both trees.
- R3, row C4 of `docs/architecture/doc_topic_map.md` (not edited; corrected text for the lead): "implement-ticket phase count: `docs/ai/ticket-lifecycle.md:23`, `docs/ai/system_overview.md` and `docs/guides/delivery_process.md` all say 11-phase; `CLAUDE.md` no longer states a count. Resolved by TCK-20261217-DELIVERY-PROCESS-TIER-TABLE-PHASE-COUNT."
- Moved line cites in `tools/hybrid_retrieval.py` (old at f5eabfcb3 -> new), for the owning seat: `context_packet_contract.md` lines 232-233 and 431-432: 59-77 -> 67-85, 37 -> 38, 224-331 -> 287-416. `infrastructure.yaml` v2_evidence near line 6999: 59-76 -> 67-84, 104-120 -> 112-128, 127-150 -> 190-213, 164-183 -> 227-246, 193-210 -> 256-273, 224-317 -> 287-402.
- Push approval: planner go of 12-17 for 79ee7c0a3 or a later head adding only shards; pushed 055275d19.
- Content pins (planner ruling 2026-12-18): three closed 08-02 decision tickets' tests pinned `tools/hybrid_retrieval.py`; the entry is removed from all three with a dated comment, as TCK-20260817 did for other files. `context_packet_assembler.py` stays pinned.

## Test Summary
- 7 touched test files on u24desktop (2026-12-18, HOST GO): 179 passed, 1 skipped: hybrid_retrieval, search_mcp, knowledge_index_staleness, graph_rebuild, retro_nudge_hook, session_resolve_and_hook, doc_classification_list. `tests/tools/` as a whole runs on GitHub CI (AC4).
- Measured rebuild in the main checkout (graphify 0.9.70; the repo pins 0.9.104 and `.venv-knowledge` lacks the pin): update 3m38s wall, 237s user, peak RSS 3.3 GB, lowest MemAvailable 3.1 GB; prune 4s, 0.4 GB. Graph now 72842 nodes, 213420 links, 124.5 MB.
- PR CI at 897b919dd: 21 ok, 5 skipped, 2 jobs red on those 3 pin tests only. The fix was not run on the host (window released); CI runs it.

### E3 (item 8, AC2)
Index: /mnt/data/Working/rpg-based-simulation/agent-working/.index/knowledge-index/knowledge.db (1797215310). Factor 0.5. Rank of the pre-registered document in the top 8; - is a miss.

| # | Query | before (origin/main) | 2a only | 2b literal | 2b wider |
|---|---|---|---|---|---|
| 1 | damage formula calculation | 2 | 1 | 1 | 1 |
| 2 | XP curve and level up scaling | 4 | 2 | 2 | 1 |
| 3 | atomic conservation rules for harvesting and trade | 3 | 1 | 1 | 1 |
| 4 | goal hierarchy and interruption resistance | 4 | 4 | 4 | 4 |
| 5 | regional trauma and calamities | - | - | - | 6 |
| 6 | trust appraisal and reputation | 3 | 3 | 2 | 2 |
| 7 | deterministic kernel tick loop phases | 1 | 1 | 1 | 1 |
| 8 | authoritative mutation apply path rules | 5 | 5 | 5 | 4 |
| 9 | authoritative vs non-authoritative state immutability | 1 | 1 | 1 | 1 |
| 10 | how performance is measured and claimed | 1 | 1 | 1 | 1 |
| 11 | PR lifecycle and commit contract | - | - | 8 | 2 |
| 12 | when to clear or reset an agent session | 2 | 1 | 1 | 1 |
| 13 | handover note format | - | - | - | - |
| 14 | required frontmatter fields for tickets | - | - | 8 | 4 |
| 15 | tag taxonomy categories | 8 | 1 | 1 | 1 |
| 16 | agent monitoring run and event records | - | - | - | 5 |
| 17 | simulation quality scoring pillars | 7 | 7 | 7 | 2 |
| 18 | AI-first SDLC evolution plan phases | 6 | 6 | 6 | 4 |
| 19 | search_docs versus grep retrieval preference for agents | 5 | 2 | 2 | 1 |
| 20 | intentional divergences from legacy behaviour | - | - | - | - |
| N1 | simulation semantic control plane external draft | 2 | 1 | 1 | 1 |
| N2 | codex core RPG temporal axis proposal | 3 | 3 | 3 | 1 |
| N3 | headroom context compression trial | 4 | 1 | 1 | 1 |

| Measure | before (origin/main) | 2a only | 2b literal | 2b wider |
|---|---|---|---|---|
| Top-1 of 20 | 3 | 7 | 7 | 9 |
| Top-3 of 20 | 7 | 10 | 10 | 12 |
| Top-8 of 20 | 14 | 14 | 16 | 18 |
| By name in top 8, of 3 | 3 | 3 | 3 | 3 |

The 20 queries and their documents were fixed before the runs. `before` is origin/main's `hybrid_retrieval.py`; 2b wider is the constant that ships off (R1). AC2's share is the owner's to set; the planner takes the wider-set question to them.

## Files Changed
- tools/hybrid_retrieval.py, tools/search_mcp.py, tools/knowledge_search.py
- tools/sessions/{graph_rebuild.py (new), seat_notes.py, session_start_hook.py, systemd/graph-rebuild.{service,timer} (new)}
- tools/agent-monitoring/retro_nudge_hook.py, tools/handover_home.py
- tests/tools/{test_hybrid_retrieval, test_search_mcp, test_knowledge_index_staleness, test_retro_nudge_hook, test_graph_rebuild}.py
- docs/guidelines/{agent_working_environment, retrieval_preference}.md, docs/guidelines/session_roles/handover_notes.md, docs/agent-monitoring/README.md

## Completion Summary
Items 2-6 and 8 are done; item 1 moved out and item 7 is parked by the owner (see notes). AC2: before and after numbers are recorded; the share is the owner's to set. AC3 and AC5 have tests. AC4: the touched files passed on the host; `tests/tools/` as a whole runs on the PR's CI.
Open for others: the owner installs the systemd timer; `.venv-knowledge` lacks the pinned graphify 0.9.104; the moved line cites above; the wider down-weighting set stays off.
