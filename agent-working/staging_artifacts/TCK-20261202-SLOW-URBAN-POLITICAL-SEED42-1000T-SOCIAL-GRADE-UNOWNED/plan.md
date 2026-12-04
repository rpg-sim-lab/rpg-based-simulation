---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED
artifact_type: plan
tags: [regression]
---

# Plan: per-rule SOCIAL breakdown, urban_political s42 1000t, A 6021160c4 vs B 183db2e9c

This is the first step only (owner #1045 7410894649 B5; dispatch 7417082241 item (2)). It is investigation only: no src/, test, anchor or known-entry change. The kit lands under `tools/rpg_measure/`, and its run output stays on /data.
Nothing runs until rpg-planner-ubuntu has checked the record set and lead-planner's S9 GO id for that run is on #1045.
The reading of the code and of where each number comes from is in `investigation.md`.

## Kit (new files, `tools/rpg_measure/`; branch `rpg-ubuntu-social-score-breakdown`, local commits only)

1. `social_score_tally_spy.py`, one process per arm. The name carries the gate word `tally_spy`, so other lanes' `busy_gate.sh` can see it. It runs with cwd = the frozen tree and `PYTHONDONTWRITEBYTECODE=1 python -B`, and imports the TREE's own code:
   - `tools.calibrate_simq`: `_resolve_profile`, `_load_profile_feature_flags`, `_load_weights`, `_run_engine(audit_mode=True)`, `_build_hub`, `_replay_jsonl_through_hub`. This is exactly the test's path (`test_corpus_diversity.py:948-967`), with the same world, profile, seed, ticks and default `entity_count`.
   - Before the replay it wraps `add` on the hub's SOCIAL `PillarAccumulator` instance only. The wrapper calls the real `add` and records `(tag, delta, tick, event_type)` only when `add` returns True, so a redelivery is excluded exactly as `raw_score` excludes it. Nothing about scoring changes, and no other pillar is touched.
   - It also counts every `event_type` in the run's `simulation_events.jsonl`, scored or not (a full histogram), plus `contract_offer_created`, which SOCIAL counts but does not score.
   - Output: one JSON with
     - per tag: count, summed delta, and share of raw_score;
     - SOCIAL `raw_score`, `event_count`, `last_event_tick`, final tick, `D = max(tick // 4, last_event_tick)`, `normalized_score`, grade;
     - the event-type histogram;
     - the tree sha and the run id.
   - The engine run dir is moved out of the tree into the out dir, so the tree stays clean for the `diff -rq` check.
2. `social_score_breakdown_summary.py`: reads the two JSONs and writes `breakdown.md`:
   - the side-by-side A vs B table per tag (count, summed delta, share, and the B - A delta in raw points);
   - the normaliser row;
   - the raw-count rows (step 3);
   - the 2-3 tags with the largest |B - A| raw-point move, ranked;
   - the positive-control lines.
   It states no cause.
3. `social_score_breakdown_launch.sh`, modelled on `replay_digest_launch.sh`:
   - `dry` and `run <GO id>` modes;
   - a fresh `git archive` of A and B into `/data/vboxuser/social-score-breakdown/trees/<sha>`, with STOP if the root exists;
   - a tree check against `git ls-tree -r`;
   - the two arms ONE AT A TIME (A then B), each in its own `systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0` under `taskset -c 4-5`, launched with `setsid`;
   - a refusal while any other process is pinned to cpus 4-5, or while `MemAvailable` < 3 GB;
   - `TMPDIR` on /data;
   - a watcher with a stated timeout;
   - it deletes nothing, writes a seal (SHA256SUMS) last, and edits nothing after the seal.
4. `social_score_breakdown_manifest.json` for `kit_preflight.py`: the kit files with their sha256, the entry command, the recorded fields and a hook `count_path` on the per-tag counts.

## Runs (each needs its own S9 GO)

- R0, preflight: `kit_preflight.py manifest --tree A --tree B --ticks 10`. It is small (a 10-tick fixture per tree) and gives the packet's preflight line, evidence: executed.
- R1, the two 1000-tick arms through the launcher. Wall time is unknown here. u24's grade read did both arms plus the hub in about 5 min on its host, so I'll state a 60 min per-arm watcher timeout in the record set and report the real times.

## Positive control (reported as PASS/FAIL, never explained away)

- For each arm, the sum of the recorded deltas equals SOCIAL `raw_score` exactly, and the recorded count equals `event_count`.
- For each arm, `raw_score / D` equals the report's `normalized_score`.
- A's normalized_score equals 42.108 and B's equals 31.599, to the 3 decimals cited. Both are expected exactly: the arms equal the cited trees in src/data/config/calibrate_simq (investigation section 3), and audit_mode is deterministic.

## Output (step 4)

- `breakdown.md` in the sealed out dir, plus a copy under this ticket's staging dir: one A vs B table per tag, the normaliser inputs, and the raw counts asked for in step 3:
  - contract offers created, accepted and expired; milestones, completions and lapses;
  - fights and level-ups. The event names are taken from the histogram, not guessed. If no event type carries a count, the table says so.
- The 2-3 tags that move the score most, with no verdict on cause. rpg-designer-ubuntu reads it with me, and the result goes to rpg-planner-ubuntu.

## Not in this step

- Bisecting, a fix, a re-anchor, or a known-entry change. Any next step is the planner's and owner's call after the read.
