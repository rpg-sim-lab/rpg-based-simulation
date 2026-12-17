---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY
tags: [ai]
---

# Test plan

Pytest runs on GitHub CI (owner 7678196033). Any local run takes an rpg-planner slot first.

| Item | Test (tests/tools/) | Cases |
|---|---|---|
| 2a | test_hybrid_retrieval.py | a doc_id repeated in a channel counts once and keeps the best row |
| 2b (AC5) | test_hybrid_retrieval.py | at equal relevance, historical plan and status-less brainstorm rank below a current doc; by-name query still returns them; active brainstorm unpenalised; missing file or bad frontmatter does not raise |
| 2b | test_search_mcp.py | results carry authority/status/kind; lexical-only path orders the same |
| 3 | test_search_mcp.py | flag present in a non-owner checkout, absent in the owner (list shape kept), coexists with stale and degraded |
| 4 | test_graph_rebuild.py | skips on a busy gate, a non-main branch, low memory; runs update then prune otherwise (both faked); SessionStart line with and without a report |
| 5 (AC3) | test_seat_notes.py, retro nudge tests | warns over 8000, silent under; history files ignored; warns after the once-per-session nudge already fired; never raises |
| 6 | session start hook tests | line only when cwd differs from its resolved path (symlinked tmp dir) |
| (a) | test_doc_classification_list.py | fixture tree: status, dead path, restates; writes nothing |
| (b) | tests/docs | existing |

E3 (AC2): the 20 + 3 queries, before (recorded), after 2a, after 2b. Not a pytest.
Re-read tools/eval_search.py expectations, which 2a and 2b can move.
