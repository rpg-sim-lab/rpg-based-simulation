---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY
tags: [ai]
---

# Investigation: search ranking, branch-content marking, E3 baseline (items 2, 3, 8)

## Method

- **Executed:** 23 `mcp__knowledge-search__search_docs` calls (default mode, top_k 8) and `search_health`; read-only counts over `docs/REGISTRY.yaml`, `docs/` frontmatter, and main's `knowledge.db` (opened `mode=ro`).
- **Inspected only (source read):** everything said about code behaviour below.
- **Not done:** no pytest, no index build, no `src/` import, no code edit. No proposed ranking change was simulated, so there are no predicted after-numbers.
- **Index measured:** version 2026-12-14T02:28:30Z, 18220 chunks; every answer carried `stale: {changed 31, new 57, removed 0}`. The correctness of those counts was not checked (the E3 per-checkout staleness half is open).
- Expected documents were written down before the queries ran.

## How ranking works today

- `tools/search_mcp.py:144` `_run_search` -> `:179` `_search_shared_or_local` -> shared server (runs `search_mcp._search`), else in-process `:237`; while the server starts, BM25-only `:198`.
- `tools/search_mcp.py:261` calls `hybrid_fuse_and_filter` with no `registry_index`, so every row resolves to `unrated` (`hybrid_retrieval.py:251`, `:104-120`). The result dict (`search_mcp.py:286-296`) has no authority or status. `:298` re-sorts by score.
- `tools/hybrid_retrieval.py:224-331`: top `min(top_k*4, 50)` (`:185-190`) from each of dense and BM25, optional include/exclude filter (`:127-156`, unused by callers), then RRF `sum 1/(60+rank)` (`:59-77`), sorted at `:299`. No down-weighting of any kind.
- `tools/knowledge_search.py:1176` (CLI `query` hybrid) uses the same function. `:565` `_hybrid_score` serves only the CLI vector/keyword paths and `search_server.py`.
- Corpus (`knowledge_search.py:174-258`, `:278-293`): done tickets' Request Summary, stored `investigation.md` (first 500 chars), `working_log.csv` rows, and `docs/**/*.md` except `archive/` and `lab/`. `docs/brainstorm/**` IS indexed.
- Side finding: `search_mcp._search` accepts `mode` and never reads it, so MCP `mode="vector"/"keyword"` is hybrid.

### Defect found: duplicate `doc_id` inflates history (largest cause in the baseline)

A done ticket, its investigation and its working-log row share one `doc_id` (the ticket id). `reciprocal_rank_fusion` adds a contribution for every occurrence in a channel list, so one id can collect up to six or more. In main's index 3027 ids are duplicated, covering 7928 of 18220 rows (`doc_chunk` ids are unique).

- The maximum score for a single-occurrence document is 2/61 = 0.0328. In 14 of the 20 queries the top result scored above it (up to 0.1154), and all 14 were ticket, investigation or working-log entries.
- `row_by_id` is also keyed by `doc_id` (`hybrid_retrieval.py:261`, `:280-284`), so the path shown is whichever duplicate was written last (dense) or first (lexical-only).

## Authority and status at query time

`docs/REGISTRY.yaml` (4539 entries):

| Area | Entries | status | authority |
|---|---|---|---|
| `docs/**` | 741 | all filled except 3 empty guides; `docs/plans`: 174 active, 79 historical, 8 idea | all filled |
| `agent-working/tickets/done` | 3405 | none | none |
| `agent-working/tickets/todos`, `inprogress` | 393 | none | none |
| `docs/brainstorm/**` | 0 (skipped by `tools/generate_registry.py:64`) | n/a | n/a |
| `stored_artifacts`, `working_log.csv` | 0 | n/a | n/a |

`docs/brainstorm` has 34 `.md` files: 19 active, 1 historical, **14 with no status** (matches the 14 in TCK-20261116-BRAINSTORM-DOCUMENTS-WITHOUT-A-STATUS-GET-ONE). About five of the 14 are generated `*_view.md` files.

Consequence: the registry alone cannot identify brainstorm status. Frontmatter must be read, at build time or at query time.

Also: `load_registry_index` is `lru_cache(maxsize=1)` on the path (`hybrid_retrieval.py:84`), so a long-lived server never sees a regenerated registry.

## Item 2: design options

| Option | What | Rebuild | Assessment |
|---|---|---|---|
| A | Store status/authority columns in `knowledge_docs` at build | Full rebuild, schema change | Clean, larger; incremental build must keep it too |
| B | Query-time weight from the file's frontmatter | None | **Recommended** |
| C | Query-time weight from REGISTRY only | None | Misses all brainstorm files; fails the owner's wording |
| D | Hard two-tier (all current before all history) | None | Meets "rank below" literally, but history drops out of top 8 ("stays searchable" suffers) |

**Recommended (B), in two steps:**

1. **Dedupe per channel** by `doc_id`, keeping the first (best) occurrence and its row. Query-time, a few lines. This is a fix, separable from the weighting, and worth measuring alone first.
2. **Post-fusion multiplier** in `hybrid_fuse_and_filter`, applied before the `top_k` cut:
   - `docs/**` rows: read `status`/`authority` from the file's frontmatter under the index owner root (`_ks._index_owner_root(db)`), only for the at most ~100 candidates, cached by mtime. `historical` (any docs area), or missing status under `docs/brainstorm/`, gets the weight. Start at 0.5 and tune on E3.
   - By-name exemption (AC5): no penalty when the query contains the ticket id or path, or all non-date tokens of the file slug. Split slugs on `-` and `_`; `_tokenize` (`knowledge_search.py:511`) keeps underscores, so do not reuse it unchanged. Without the exemption a penalised named document can fall below ordinary current hits.
   - Return `authority`, `status` and `kind` in each MCP result (the plan's section 26 asks for `authority` and `doc_type`). `HybridResult` already has `authority`, `freshness`, `kind`; keep the names.
   - A multiplier lowers rank but does not strictly guarantee "below every current document". AC5's fixture test should fix equal relevance and assert the order.

**Scope decision for the planner/owner.** The owner's wording (Q2) is "historical plans and status-less brainstorm documents". The baseline's competitors are mostly done tickets, investigations and working-log rows, which have no registry status. Plan section 26 says "History is down-weighted by default unless asked for" and lists historical tickets and investigations as a low tier. Extending the weight to `source_type in {ticket, investigation, working_log}` goes beyond the quoted decision. I expect the literal wording plus dedupe to leave many of the baseline misses (untested). Ask before extending; make it one constant.

**Files to change**

- `tools/hybrid_retrieval.py`: dedupe, status resolver, multiplier, by-name check. Put it here so MCP, shared server and CLI inherit it.
- `tools/search_mcp.py`: add the fields in `_search`; apply the same weighting in `_search_lexical` (`:198-234`), a separate third ranking path.
- `tools/knowledge_search.py`: only if the CLI output should print the new fields.
- `tools/search_shared.py`: only if a new module is added (add it to `_CODE_FILES`, `:67`).
- Docs naming search behaviour, plus `docs/guidelines/intentional_divergences.md` is not relevant (tooling, not mechanics).

**Deployment note:** the shared server runs the main checkout's code (`search_shared.py:111-128`), so a worktree edit does not change live results until merged and pulled. After-numbers must be taken after merge, or with a documented in-process run.

**Tests** (`tests/tools/`, CI only per the ticket)

- `test_hybrid_retrieval.py`: duplicate ids count once; historical plan and status-less brainstorm rank below an equally ranked current doc; by-name query returns it (AC5); active brainstorm unpenalised; missing file or bad frontmatter does not raise.
- `test_search_mcp.py`: result carries the new fields; lexical-only path applies the same order.
- `tools/eval_search.py` results will shift; re-read its expectations.

**Index rebuild:** not required for B or the dedupe.

## Item 3: mark branch content as not indexed

`search_mcp.py:87-91` points a worktree at main's index. `tools/start_search_mcp.sh` runs `search_mcp.py` from its own script directory, and `.mcp.json` names it by relative path, so in a worktree session the client process should see the worktree as its own root (inferred; verify on a live worktree server).

| Where | Cost | Note |
|---|---|---|
| Result wrapper in `_run_search` (`:144-159`), next to `stale` | small | Reaches the reader at the moment of use. **Recommended** |
| `search_docs` docstring (`:386-398`) | trivial | Static, cannot say which checkout or whether it applies |
| SessionStart hook line | small | Seen once, lost after compaction |

Recommended: when `_TOOLS_DIR.parent` differs from `_ks._index_owner_root(_DB_PATH)`, return `{"results": [...], "not_indexed": "this worktree's branch content is not indexed; results are from <root>"}`, merged with `stale`/`degraded`. Mirror it as one stderr line in `cmd_query` (`knowledge_search.py:1117-1119`) and a field in `search_health` (`search_mcp.py:302`).

Limits: the main checkout's own uncommitted or new files are covered by `stale`, not by this. If main's checkout sits on a feature branch, this flag stays silent.

Files: `tools/search_mcp.py`, `tools/knowledge_search.py`. Tests: flag present when own root differs, absent in the owner checkout (the bare-list contract stays), coexists with `stale` and `degraded`. No rebuild. It changes the return shape for worktree callers from list to dict; the dict shape already exists for `stale`.

## E3 baseline

Rank = position of the pre-registered document. "Above" lists what ranked higher (for misses, what filled the top 8). T done ticket, I investigation, W working log, Hp historical plan, B0 status-less brainstorm. **H/B** = a history item (T, I, W, Hp) or B0 is above it.

| # | Query | Expected (under `docs/`) | Rank | Above | H/B |
|---|---|---|---|---|---|
| 1 | damage formula calculation | mechanics/02_combat_laws | 2 | I | yes |
| 2 | XP curve and level up scaling | mechanics/01_entity_anatomy | 4 | I, I, T | yes |
| 3 | atomic conservation rules for harvesting and trade | mechanics/03_economic_laws | 3 | W, I | yes |
| 4 | goal hierarchy and interruption resistance | mechanics/04_strategic_cognition | 4 | active plan note, engine/authoritative_pipeline, systems/strategic_cognition | no |
| 5 | regional trauma and calamities | mechanics/05_world_evolution | not in top 8 | T x5, W, divergences, world_rules | yes |
| 6 | trust appraisal and reputation | mechanics/07_social_political_dynamics | 3 | T, B0 | yes (B0) |
| 7 | deterministic kernel tick loop phases | engine/kernel | 1 | - | no |
| 8 | authoritative mutation apply path rules | engine/authoritative_mutation_pipeline_contract | 5 | W, three engine docs | yes |
| 9 | authoritative vs non-authoritative state immutability | core/state | 1 | - | no |
| 10 | how performance is measured and claimed | engine/performance_contract | 1 | - | no |
| 11 | PR lifecycle and commit contract | guides/delivery_process | not in top 8 | T x4, W, active plan, Hp, B0 | yes (B0) |
| 12 | when to clear or reset an agent session | guides/agent_session_reset_boundaries | 2 | W | yes |
| 13 | handover note format | guidelines/session_roles/handover_notes | not in top 8 | T x3, W x3, I, reset-boundaries section | yes |
| 14 | required frontmatter fields for tickets | guidelines/frontmatter_schema | not in top 8 | I, T x4, W, Hp, audit | yes |
| 15 | tag taxonomy categories | guidelines/tag_taxonomy | 8 | T x3, W x3, guides/ticket_tagging | yes |
| 16 | agent monitoring run and event records | guides/agent_monitoring | not in top 8 | T x3, W x2, I, two other docs | yes |
| 17 | simulation quality scoring pillars | guides/simulation_quality | 7 | I, W x3, T, guides/stack2 | yes |
| 18 | AI-first SDLC evolution plan phases | plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN | 6 | W, T, three sibling plan docs | yes |
| 19 | search_docs versus grep retrieval preference for agents | guidelines/retrieval_preference | 5 | W x3, T | yes |
| 20 | intentional divergences from legacy behaviour | guidelines/intentional_divergences | not in top 8 | T x2, Hp, active brainstorm, four other docs | yes |

**Baseline**

| Measure | Value |
|---|---|
| Top-1 | 3/20 (15%) |
| Top-3 | 7/20 (35%) |
| Top-8 | 14/20 (70%) |
| Queries with a history item or B0 above the expected doc | 16/20 |
| Queries with B0 above or in a missed top 8 | 2/20 (6, 11) |

Strict single-target scoring. Acceptable companions that ranked: Q1 damage_formula_contract (3), Q3 resource_conservation_contract (4), Q8 authoritative_apply_contract (3), Q13 reset boundaries "Handover note format" (6), Q17 stack2 (6). Query 4's expected rank is held down by current documents only.

**By-name (AC5) baseline**

| # | Query | Document | Kind | Rank | Above |
|---|---|---|---|---|---|
| N1 | simulation semantic control plane external draft | brainstorm/simulation_semantic_control_plane_external_draft | historical brainstorm | 2 | I |
| N2 | codex core RPG temporal axis proposal | brainstorm/codex/2026-08-28-core-rpg-temporal-axis-proposal | status-less | 3 | T, W |
| N3 | headroom context compression trial | plans/agent_infrastructure/headroom_context_compression_trial | historical plan | 4 | W, T, I |

All three are returned today; AC5's "still returns it" means they must stay in the top 8.

**Proposed thresholds (for the owner to set; not set here)**

- Top-3 at least 14/20 (70%); top-1 at least 8/20 (40%); top-8 at least 18/20.
- AC5: 3/3 by-name queries stay in the top 8.
- No query's rank gets worse by more than 2 places.

These are aspirations, not measured as attainable. Suggest setting the share after a dedupe-only run and a dedupe-plus-weight run on the same index.
