---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-CONTEXT-PILOT-SWITCH-ON-LAUNCH-WINDOW-AND-PRECOMPACT-HOOK
phase: done
date: 2026-12-22
tags: [process-improvement]
---

# TCK-20261222-CONTEXT-PILOT-SWITCH-ON-LAUNCH-WINDOW-AND-PRECOMPACT-HOOK

## Title
Switch the context pilot on: launch window for the two testing seats and the PreCompact hook entry

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R2

## Estimate
files 3; src 0; layers 0

## Request Summary
Apply the two diffs of the context pilot that the owner approved (#1093 7944111649), after the supporting code of TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS has merged.

## Scope
Exactly the two diffs of plan section 6 of TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS (as at bc08c5de3), copied here, plus the launch test.

`tools/sessions/launch.py`, in `build_command` (plus the import of the constants and a launch test):

```diff
     cmd += ["--name", target.instance, "--agent", agent_name(target.role), "--agents", agent_definition(target.role, root)]
-    return cmd, {"SESSION_ROLE": target.instance}
+    env = {"SESSION_ROLE": target.instance}
+    if target.instance in COMPACTION_PILOT_SEATS:
+        cmd += ["--autocompact", str(PILOT_AUTOCOMPACT_WINDOW)]
+        env[PILOT_WINDOW_ENV] = str(PILOT_AUTOCOMPACT_WINDOW)
+    return cmd, env
```

A flag, not `CLAUDE_CODE_AUTO_COMPACT_WINDOW`: `--dry-run` shows it, child processes do not inherit a window, and `/autocompact` can still change it in the seat.

`.claude/settings.json`, a new key in `hooks`:

```diff
+    "PreCompact": [
+      {
+        "matcher": "auto",
+        "hooks": [
+          {
+            "type": "command",
+            "timeout": 5,
+            "command": "R=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; test -f \"$R/tools/sessions/seat_hook.py\" || exit 0; python3 \"$R/tools/sessions/seat_hook.py\" 2>/dev/null || true"
+          }
+        ]
+      }
+    ],
```

Launch test: the two pilot instances carry `--autocompact 283000` and `SEAT_AUTOCOMPACT_WINDOW`, including on resume; `testing-implementer-2` and other roles do not.

settings wiring: run, with the diff applied, every test that reads `.claude/settings.json` hooks by position, count or content (#1188 broke on these): `test_settings_json_hooks_wiring` (PreToolUse == 7, PostToolUse == 6), `test_delivery_pre_push_advisory` (reads that count assertion's text), `test_session_guard` (PreToolUse[-1]), `test_capability_envelope_baseline`, `test_bash_secret_scan_hook`, `test_context_search_hook`, `test_settings_json_edit_write_hook_sidecar_scope`, `test_config_change_warning`, `test_graphify_link_and_prune`, `test_session_layer_measures`, `test_session_settings_freshness`. A new `PreCompact` key should move none of the counts; add its own wiring assertion.

Order: after the PR of TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS merges. The relaunch of both seats comes after this ticket's own merge.

## Out of Scope
- Any other seat, window size or hook behaviour: a new owner ask.

## Acceptance Criteria
1. `launch.py --dry-run` shows the flag for the two pilot instances only, with the launch test.
2. `.claude/settings.json` has the `PreCompact` entry as above, with a wiring assertion, and the tests that pin hook positions or counts pass.

## Related Tickets
- TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS (supporting code)
- TCK-20261222-CONTEXT-PILOT-LIVE-COMPACTION-CHECK-AND-REPORT (live check and report; waits on this and the relaunch)

## Related Docs
- docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261217-CONTEXT-PILOT-NOTE-WARNING-AND-COMPACTION-FOR-TESTING-SEATS/

## Related Code Areas
- tools/sessions/launch.py, .claude/settings.json

## Assumptions / Open Questions
1. 283k is the proposed window; the point where compaction fires under it is checked by the live ticket.

## Durable state, lifecycle and clocks
N/A: tooling only; no simulation state.

## Problem
The pilot code is inert beyond the 225k note line until the seats are launched with a window and the hook is registered.

## Approach
Apply the two approved diffs and add the launch and wiring tests.

## Revert Path
Revert this PR and relaunch the two seats.

## Implementation Notes
Both diffs applied as written in Scope; nothing else changed in `launch.py` or `.claude/settings.json`.

A seat launched from inside a pilot seat's shell would inherit `SEAT_AUTOCOMPACT_WINDOW` (the launcher passes its own environment on). Left as approved; it changes only that seat's 250k line, and only if it is a pilot instance.

`--dry-run` for the three testing instances. All three were live, so the launcher refused them here; the output is from a shallow scratch clone with empty seat state, with `--allow-stale --branch dryrun`, `<repo>` standing for the clone:

```
DRY RUN: SESSION_ROLE=testing-planner SEAT_AUTOCOMPACT_WINDOW=283000 claude --name testing-planner --agent session-testing-planner --agents '<<repo>/tools/sessions/cards/session-testing-planner.md>' --autocompact 283000   (cwd <repo>/.claude/worktrees/testing-planner)
DRY RUN: SESSION_ROLE=testing-implementer SEAT_AUTOCOMPACT_WINDOW=283000 claude --name testing-implementer --agent session-testing-implementer --agents '<<repo>/tools/sessions/cards/session-testing-implementer.md>' --autocompact 283000   (cwd <repo>/.claude/worktrees/testing)
DRY RUN: SESSION_ROLE=testing-implementer-2 claude --name testing-implementer-2 --agent session-testing-implementer --agents '<<repo>/tools/sessions/cards/session-testing-implementer.md>'   (cwd <repo>/.claude/worktrees/testing)
```

## Test Summary
`rpg_light.sh`: 832 passed, 1 skipped over every `tests/tools` file that reads `.claude/settings.json` or imports the launcher, plus the context, pilot and note tests. New: the launch test over every roster instance (with and without resume) and the `PreCompact` wiring assertion.
Known gap: no live compaction has run; both testing seats need a relaunch through `launch.py`.

## Files Changed
`tools/sessions/launch.py`, `.claude/settings.json`, `tests/tools/{test_session_launch,test_settings_json_hooks_wiring}.py`, `docs/agent-monitoring/schema.md`.

## Completion Summary
The two testing seats get the compaction window at launch and the `PreCompact` note check is registered; both seats need a relaunch through `launch.py`, a `/clear` is not enough.
