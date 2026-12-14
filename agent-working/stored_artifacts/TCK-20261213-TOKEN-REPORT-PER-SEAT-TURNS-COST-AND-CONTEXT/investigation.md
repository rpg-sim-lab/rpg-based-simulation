---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261213-TOKEN-REPORT-PER-SEAT-TURNS-COST-AND-CONTEXT
artifact_type: investigation
tags: [agent-monitoring, process-improvement]
---

# Investigation

Written at close (2026-12-13), not before the plan. It records what was read while planning and building.

- `tools/agent-monitoring/token_report.py` already groups usage by message and turn, names a turn's trigger (including `peer_message`) and resolves the seat from the transcript, so the per-seat table needs no change to attribution.
- `tools/agent-monitoring/real_token_usage.py` `context_tokens` already uses the owner's context formula (input, cache read, cache write).
- Seat names come from `tools/sessions/roster.load_roster`; transcripts that match no roster seat are reported as one "(other sessions)" row.
- A failed call is written to the transcript with zero usage. Counted as a turn's last message it would report a context of 0, so zero-usage messages are ignored. This rule is not in the plan.
- A `--json` file is written with sorted keys, so the formatter must not take the window order from the dict. The first test run caught this.
- No duplicate: TCK-20261116-SDLC-ATTRIBUTION-FIELDS-AND-COORDINATION-METRICS overlaps only in messages per close.
