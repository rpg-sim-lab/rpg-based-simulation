---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS
artifact_type: test_plan
phase: done
date: 2026-12-22
tags: [process-improvement]
---

# Test plan: CONTEXT-PILOT

tests/tools only, tmp_path state roots and fixture notes and transcripts; light runner; no seat is started or compacted.

- context_warning: pilot seat at 224k silent, 225k the note line, second call silent, 250k the 250k line; with the window env the pilot 250k text, without it today's; with the env 274k no second line, 275k today's reset line once, re-armed below 275k; a first reading already at or over 275k gives the reset line only; below the threshold re-arms; non-pilot and `testing-implementer-2` silent at 225k and unchanged at 250k; unbound session as non-pilot; the transcript is read once per call (spy on `last_context`).
- Timing: hook median of 5 runs before and after, recorded in the ticket.
- precompact_state: current; missing file; each stale reason alone (flag, no NOW block, older than the own commit, older than a sent request); inside the 10-minute tolerance is current; a received message, a sent `fyi` and a fetched merge commit do not make it stale.
- seat_hook PreCompact: plain text (not JSON), exit 0 for current, stale, missing and for a broken check; row written; write failure ignored; non-pilot seat prints nothing; subagent payload silent.
- launch: the two pilot instances carry `--autocompact 283000` and the env var, including resume; `testing-implementer-2` and other roles do not (ships with the owner-approved diff).
- settings wiring: run, with the diff applied, every test that reads `.claude/settings.json` hooks by position, count or content (#1188 broke on these): `test_settings_json_hooks_wiring` (PreToolUse == 7, PostToolUse == 6), `test_delivery_pre_push_advisory` (reads that count assertion's text), `test_session_guard` (PreToolUse[-1]), `test_capability_envelope_baseline`, `test_bash_secret_scan_hook`, `test_context_search_hook`, `test_settings_json_edit_write_hook_sidecar_scope`, `test_config_change_warning`, `test_graphify_link_and_prune`, `test_session_layer_measures`, `test_session_settings_freshness`. A new `PreCompact` key should move none of the counts; add its own wiring assertion.
- Negative check: the new tests fail without the change.
- Live, not a unit test: first pilot compaction, reread lines present and `preTokens` near 250k.
