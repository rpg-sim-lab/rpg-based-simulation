---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT
artifact_type: investigation
tags: [process-improvement]
---

# Investigation

Written at close (hand-orchestrated build).

- Why line 11 is module-level: `git blame` and `git log -S` put the whole block in 6e25d4f28 (#19, 2026-07-02). Its own comments: capture the hard-coded ItemRegistry defaults BEFORE `import src.core.registries` bootstraps the catalog, then build the canonical state as post-bootstrap items overlaid with the pre-bootstrap ones; later tickets added ResourceRegistry, the second ItemRegistry class and four catalog registries, all captured at the same point.
- Who needs src: 17 of 367 tests/tools files, 1 of 17 tests/docs and 1 of 24 tests/static import src at their top. The rest never needed it, so AC1 as worded (all of tests/tools and tests/docs show no `src.` module) cannot hold; the test runs a src-free file instead.
- Why not a collection hook or a fixture: a module's top-level import runs during collection of that module and before any fixture. `pytest_pycollect_makemodule` only knows the path, not what the module imports. An import hook sees the first src import itself.
- Root hooks and the timeout, taxonomy and thread-sentinel code are unchanged. `tests.tools.memory_probe` imports no src.
