**Owner ask (one list), Brief B: TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK** (rpg-planner-ubuntu, 2026-12-05; owner move #1045 7438036341 item 1; answers 7438152935; config ownership 7438352062). Built by rpg-implementer-ubuntu to the diff stage. Nothing is committed, pushed or run beyond unit tests.

Patches (worktree rpg-ubuntu, branch rpg-ubuntu-cognition-divergence-episode on main 19043cc2b):
- /home/vboxuser/hc-cognition/ask/code_docs.patch, sha256 c140353b6176efe39d2ea52cb94dfd5711334a14cfadfb8b2dc6ec6a9f67edff (9 files)
- /home/vboxuser/hc-cognition/ask/test_edits.patch, sha256 2c2364ea16f7a04c6295b64a4b6971333e98c5e819d9d73aabd44dec76540bd3 (6 files)
The diff stat is 15 files, +183 -76. Both patch shas and the file lists were checked by rpg-planner-ubuntu, and the scorer test hunk and the config line were read.

**A. Meaning.**
- The event `decision_divergence_detected` keeps its name. It fires ONCE PER EPISODE: a plain in/out per entity. A new top-danger id inside a held state is the same episode. The payload gains `concern_id`, as information only.
- Both emitters (the live StrategyShaper and the rollback extraction/leads.py) share one condition function and one run-scoped history (src/observability/divergence_episode.py).
- CognitionScorer scores it as the warning tag `acted_against_top_danger`, with the reason "kept non-survival work while its top concern was high regional danger".
- The COGNITION key `subjective_divergence` (+5) is kept as a reserved key.
- The `is_collapse` branch is left as it is.

**B. Value.** config/simulation_quality/scoring_weights.yaml, COGNITION: `acted_against_top_danger: -2.0` per episode. It is provisional and pre-registered (#1045 7438152935): it is set before the corpus re-run and not changed after a grade is seen.

**C. Changed existing test expectations (old → new):**
1. tests/simulation_quality/test_cognition_scorer.py:99, test name: `test_subjective_divergence` → `test_acting_against_the_top_danger_is_a_warning_not_a_divergence_reward`
2. same file :102: `rec.delta == COGNITION["subjective_divergence"]` (+5) → `rec.delta == COGNITION["acted_against_top_danger"]` (-2.0)
3. same file :103-105: `"subjective_divergence" in rec.tags` → `rec.delta < 0`; `rec.tags == ("acted_against_top_danger",)`; `"subjective_divergence" not in rec.tags`
4. tests/fixtures/event_extractor_characterization/unit_corpus.jsonl, the pinned row for test_event_extractor_information2.py::TestDecisionDivergenceDetected::test_fires_when_harvesting_during_danger (call 0, NORMAL) under configs all_off_light, all_off_normal, as_built and off_ENABLE_PUSH_EVENT_SHAPERS_PHASE2: `[1, cf50e8c18f69ade3]` → `[1, fdec6377239be158]`. The event count is unchanged; the payload hash moves only because `concern_id` was added. The fixture was regenerated with corpus.write_rows (no engine run), and every other existing row is byte-equal.
5. tests/unit/observability/extractor_characterization/recorder_plugin.py:45-46 and 58-60: a test helper, not an assertion. Snapshot and restore also carry the new episode state; without it, episode state leaked between configs.
6. tests/unit/observability/test_event_extractor_characterization.py:66 and :72: additions inside the existing reset test, which now seeds the new state and asserts that reset clears it.
Unchanged and still passing: test_event_shapers_strategy.py:396 and test_event_extractor_information2.py TestDecisionDivergenceDetected (a single update still emits 1).

**D. New tests (additions):**
- test_event_shapers_strategy.py:488: one event per episode, not one per update.
- :495: leaving and re-entering the state is a second episode.
- :505: a new top-danger id inside a held episode is the same episode, and the id is reported.
- test_event_extractor_information2.py:363-377: the same on the rollback path.
- 5 new unit_corpus rows recorded from that new rollback test.

**E. Docs and parity, riding with the change:**
- docs/simulation_quality/quality_scoring_contract.md: the COGNITION table gets the new row, and subjective_divergence is marked reserved.
- docs/simulation_quality/event_type_coverage.md, two rows.
- docs/parity_ledger/strategic_cognition.yaml STRAT-242.
- docs/parity_ledger/infrastructure.yaml INFRA-240, plus a dated follow-up in its tolerance note (history not rewritten).

**Tests on the uncommitted tree** (raw under /home/vboxuser/hc-cognition/):
- observability 1272 passed; simulation_quality (not slow) 540 passed; unit/engine 1819 passed; architecture/docs/integrity/static (not slow) 577 passed.
- tests/tools in pieces: 6654 collected = 6654 results.
  - 4 knowledge_search reds: host-known.
  - 1 registry drift: the uncommitted ticket move; it clears on commit.
  - 1 timing test over its bound under load: it passes 3/3 on a clean main tree and 3/3 in isolation.
- make code-health OK.

**What the yes covers:** A, B and C. Then the commit, the push and PR (their own asks), and the corpus re-runs of simq_routing_test s42 500/1000 and urban_political s123 500. Those re-runs are measured only, each with its own record set and GO. Their before/after grades and any proposed anchors go to rpg-planner for a ruling, and any anchor change is a separate owner ask.
