---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS

## Title
token_report gains tokens per changed line, PRs per day, peer-triggered share and start-pack size, attributes headless runs, and freezes a baseline

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C4. (1) Freeze the baseline now: run token_report for the two 6-day windows quoted to the owner and save agent-working/agent-monitoring/reports/seat-comms-baseline-2026-12-19.md (this step needs no code change; host slot asked like any run). (2) Add columns: tokens per changed line (src+data and all) per PR and per window, PRs merged per day, peer-triggered turn share in percent per seat kind, start-pack size. (3) Attribute headless sessions through the run records (session id to role, slot, ticket, phase) once C1 writes them; until then the heuristic. (4) A `planner_dispatch` trigger class for headless phase openings, reported beside peer_message. (5) `--compare-at <cut>` prints the four metrics side by side.

Scope addendum 2026-12-21 (owner #1093 7900370266, cost-weighted split): (2b) per seat and per window, report fresh input, cache-write (5m and 1h TTL apart), cache-read and output tokens as separate columns, each assistant message counted once (dedupe by message id). Add a modelled cost line that weights each class by its relative price: fresh input 1, cache-write 5m 1.25, cache-write 1h 2, cache-read 0.1, output 5. Keep the weights in one data table, not inline. The line is labelled "modelled": there is no billing source. (2c) Re-freeze the baseline: the same two windows and bounds as 892c9a07f, rerun from the same transcripts, saved as a new dated file. The 892c9a07f file is never rewritten; the new file cites it, and its raw totals must match the old ones or the report names the difference. (5') `--compare-at` and the C5 after-report judge each piece on cost-weighted tokens per src PR and per changed src+data line, beside raw tokens. If the cost-weighted figures show no change, the report says so in one plain sentence, because the epic's premise is what is being tested. Check (done 12-21 by the planner on a sample: 315/315 messages from 2026-12-07 on carry input/cache_creation/cache_read/output plus the 5m/1h split): the transcripts carry the split per message. If any window message lacks it, the report gives that count and share and never estimates the missing split. (2d) Cost-weighted peer-triggered share: the modelled cost of peer-triggered main-session turns over the modelled cost of all turns, per seat kind (implementer / coordination / RPG seats, same kinds as the baseline), beside the raw turn share. Order (lead advice 12-21, planner OK): (2b)+(2c)+(2d) run first, right after R15 stage A and before C1, as read-only transcript reads; (2c) result goes to the planner, then lead, then owner. (3)-(5') stay after C1.

## Out of Scope
Changing token_report's existing tables; the C5 after-report itself.

## Acceptance Criteria
AC1: baseline file committed with the four metrics for both windows. AC2: each new metric has a fixture test. AC3: a -p transcript fixture (from the C1 spike) is attributed to role, ticket and phase, and its opening counts as planner_dispatch, not user. AC4 (owner 7900370266): each seat-and-window row gives fresh input, cache-write 5m, cache-write 1h, cache-read and output tokens; a fixture with two lines of the same message id counts it once, and a fixture message without the split is counted under "no split" and never estimated. AC5: the modelled cost line reads its weights from one data table and is labelled "modelled" in every output; a fixture test checks the weighting. AC6: the baseline is re-frozen with the AC4/AC5 columns for the same two windows as 892c9a07f, the old file is untouched, and the raw totals match it or the difference is named. AC7: `--compare-at` and the after-report print cost-weighted tokens per src PR and per changed src+data line beside raw tokens, and print a plain "no cost-weighted change" sentence when the change is inside the stated noise band; a fixture covers both outcomes. AC8: the re-frozen baseline gives the cost-weighted peer-triggered share per seat kind for both windows beside the raw turn share; a fixture with one peer and one user turn of different class mixes checks the weighting.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC (parent); sequence in SEQUENCE.md of this folder.

## Related Docs
agent-working/staging_artifacts/TCK-20261219-SEAT-COMMUNICATION-EPIC/plan.md @ 19902700f; design_review_v1.md and design_review_v2.md in the same folder; docs/guides/cross_session_messages.md; docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
none

## Related Code Areas
tools/sessions/, tools/agent-monitoring/token_report.py, registries/session_roles.yaml

## Assumptions / Open Questions
The plan at 19902700f governs; any departure goes back to the planner before code.

## Durable state, lifecycle and clocks
N/A: no src change. Process state (run records, status lines, queue ledger) has its location and lifecycle in plan section 1.4 and C3.

## Problem
The token report cannot show the owner's four metrics, and headless sessions would fall into '(other sessions)' and count as user turns.

## Approach
Extend token_report; baseline first.

## Revert Path
Revert the commit; the baseline file stays as a record.

## Implementation Notes
Step (1) done 2026-12-19: baseline frozen in agent-working/agent-monitoring/reports/seat-comms-baseline-2026-12-19.md from host job q122 (rc 0, kit /mnt/data2/tmp-u24/awr/kits/c4_baseline_kit.sh sha256 e3ea17fc5808bb46...); raw outputs in /mnt/data2/tmp-u24/awr/c4. Steps (2)-(5) are held until the C1 spike gives a -p fixture.
Steps 2b-2d done 2026-12-21 (owner #1093 7900370266): token_report.py reports tokens by class (fresh, cache write 5m and 1h, cache read, output) per seat, a modelled cost from tools/agent-monitoring/token_cost_weights.json, and the peer-triggered share by seat kind by turns and by modelled cost; a message without the 5m/1h split is counted (no-split count and share), never estimated. 2c: the same windows re-run into agent-working/agent-monitoring/reports/seat-comms-baseline-2026-12-21-split.md (the 12-19 file is untouched; raw totals match). AC7 and steps 3-5 wait for C1.

Steps 3-5 and the metric columns of step 2 done 2026-12-23 (planner dispatch): headless sessions are attributed
through the run records (`token_report_runs.py`, read by key, so it does not import the unmerged C1 code);
`planner_dispatch` is the trigger of a recorded session's sdk opening; `token_report_metrics.py` adds the cut
metrics, the per-PR per-line table and the verdict sentence. Choices not set by the plan: the noise band is 0.10
(`token_cost_weights.json`); the verdict judges the RPG seats; start-pack size is reported as the first message's
context. The C4 AC3 fixture is the spike's s1 transcript with all text and tool inputs removed (the projects
transcript, not `stream.jsonl`, because that is what the report reads).
Cut times for the C5 run: C3 2026-12-21T18:51:14Z. C2 2026-12-22T08:43:11Z, the first status line in
`<git-common-dir>/session-roles/_status` on u24 (#1218 merged 08:22:44Z). C1: not yet known.
Planner ruling 2026-12-23: this PR closes the ticket. C1's cut time and the after-report move to the C5 ticket
(TCK-20261219-SEAT-COMMS-GO-LIVE).
Noise band, planner ruling 2026-12-23, fixed before any after-numbers: 0.15. Basis: the two ordinary baseline
windows differ by 13.3% (RPG seats modelled cost per src PR, 19,864,878 to 22,506,916) and 14.6% (per changed
src+data line, 80,425 to 92,166), from q191, so 0.10 would call noise a change; 0.15 is the larger figure rounded
up. Limit: one pair of windows is not a variance estimate, so a change just over 15% is weak evidence, and the C5
after-report must print both baseline differences next to its verdict. The band is not moved after the first
after-window is read.
Full run on real transcripts: host job q326 (head a6b98e5b5, rc 0, /mnt/data2/tmp-u24/awr/c4/full). Its baseline
rows equal the 12-19 and q191 figures (RPG tokens 2,604M to 1,364M, src+data lines 4,446 to 2,442, src PRs 18 to
10); no headless run record exists yet, and the report says so. It printed "outside the ±10%" because the band
was still 0.10 then.

## Test Summary
Host job q191 (head 7180f38c4, rc 0): tests/tools/test_token_report.py 36 passed (7 new: classes and dedupe, modelled cost, weights table, label, peer share by kind, JSON and printed report); the baseline windows re-ran with raw totals equal to the 12-19 report and no-split 0 of 29,957 messages. ruff clean on both files.
Steps 3-5 (2026-12-23, `rpg_light.sh`, rc 0): test_token_report.py and test_token_report_cut_metrics.py, 46
passed (10 new). ruff clean; mypy clean on the three token_report files (its 2 errors are older ones in
real_token_usage.py). `changed_lines` on real git for 2026-12-07..13 gives 4446 and 45974, the 12-19 baseline's
numbers. The full report ran as q326 (see Implementation Notes).

## Files Changed
tools/agent-monitoring/token_report.py, token_report_metrics.py (new), token_report_runs.py (new),
token_cost_weights.json; tests/tools/test_token_report.py, test_token_report_cut_metrics.py (new),
tests/tools/fixtures/token_report_headless_spike_s1.jsonl (new); docs/agent-monitoring/README.md; the two baseline
reports under agent-working/agent-monitoring/reports/.

## Completion Summary
The token report now shows the cut metrics with a before/after verdict on cost-weighted tokens (noise band 0.15),
attributes headless sessions through their run records, and counts their openings as planner_dispatch. Both
baselines are frozen. Carried to TCK-20261219-SEAT-COMMS-GO-LIVE (C5): C1's cut time and the after-report, which
prints both baseline differences next to its verdict. No headless run record exists yet, so attribution is
proven on the spike fixture only.
