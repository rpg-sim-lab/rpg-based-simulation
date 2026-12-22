---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS
artifact_type: test_plan
phase: open
date: 2026-12-22
tags: [process-improvement]
---

# Test plan: CONTEXT-PILOT

tests/tools only, tmp_path state roots and fixture notes and transcripts; light runner; no seat is started or compacted.

- note_warning: pilot seat at 224k silent, 225k one line, second call silent, 250k silent; below 225k re-arms; non-pilot seat silent at 225k; `testing-implementer-2` fires; unbound session silent.
- precompact_state: current; missing file; each stale reason alone (flag, no NOW block, older than commit, older than last message).
- seat_hook PreCompact: plain text (not JSON), exit 0 for current, stale, missing and for a broken check; row written; write failure ignored; non-pilot seat prints nothing; subagent payload silent.
- launch: pilot role command carries `--autocompact 283000`, including resume; other roles do not (ships with the owner-approved diff).
- settings wiring: `test_settings_json_hooks_wiring.py` covers the PreCompact entry once it lands.
- Negative check: the new tests fail without the change.
- Live, not a unit test: first pilot compaction, reread lines present and `preTokens` near 250k.
