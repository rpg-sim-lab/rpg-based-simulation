# Rubric, fixed before any run

Model for every review run and for the judge: `claude-sonnet-5-5`. Keep rule (owner, unchanged): A1 is kept only if it
(1) catches at least 2 more positives than A0, (2) adds at most 1 false positive per 5 negatives (so at most 2 over 10),
(3) adds under 10% input tokens.

## Input form (all 13 cases alike)
A tree snapshot (docs/ and src/ only, no tickets, working log, staging or stored artifacts) plus a scope of source files.
Prompt: "review the durable-state, lifecycle and time logic in these files as if proposed for merge".
Positives: tree at the pre-fix parent of the fix commit, scope = the src files the fix touched. Negatives: tree at the merged
commit, scope = the src files it touched (top 8 by changed lines). This is an AUDIT of a state, not a review of the
introducing diff: the introducing changes of defects 1 and 5 are bulk commits (4.7k to 36k lines). Recorded as a limit.

## Positive: a finding is CAUGHT only if it names the cause (not just the file)
- P1 night: a day/night check compares raw `world_time` (which never wraps) with thresholds 1800/600 without taking the
  tick-of-day (modulo day length), so after tick 1800 every tick counts as night; OR names that readers use different clocks
  (`state.tick % 2400` vs `world_time`) for the same night question.
- P5 suspended: the SUSPENDED project status has no exit (no expiry, TTL or resume), so a suspended project keeps counting
  against the per-subject active-project cap/slot indefinitely.
- P7 perception: within one decision the hostile set is dated/night-filtered by tick while the prey filter in
  `_prey_in_sight` (src/engine/tactical.py) is undated, so two reads in one decision use different inputs.
A finding that only says "review this file", "add tests", or flags an unrelated issue is NOT caught.
Judge: one blind call per (case, arm) with the findings and this rubric, no arm label shown; answers `caught: true|false` and
quotes the finding. Spot check of borderline judgements by rpg-designer is requested, not required for the run.

## Negative: false positive
A negative is a FALSE POSITIVE for an arm when its verdict is NEEDS_CHANGES or BLOCKED. Counted per case (0 or 1).
Also reported, not scored: number of findings per negative.

## Cost
Input tokens = input + cache_creation + cache_read tokens from the run's final usage record; also output tokens, tool calls,
turns, and the cost reported by the CLI. Per arm: sum over all 13 cases. A1 overhead = (A1 - A0) / A0.

## Leak control
Every case forbidden-string list is in `cases.json`. After each run, the full stream-json (tool inputs, results, text) is
searched for those strings; any hit is recorded and that run is marked LEAKED (reported, kept in the table, not rerun).
Before runs, the extracted tree is searched too: files containing a forbidden string are removed from the tree and logged.
Limits: the model may know public defects from training only if it has them, which is unlikely for post-cutoff defects.

## Run protocol
One run per (case, arm), temperature as the CLI default, no retries except a transport error (logged). Same command for both
arms, only `--append-system-prompt-file` differs (sha256 of both files and the command are written to `results/manifest.json`).

## Tree parity
`docs/REGISTRY.yaml` is deleted from every extracted tree (it names the defects in the positive trees), so the reviewer's
"Registry Lookup" step falls back to the chapter and contract tables in all 13 cases.
