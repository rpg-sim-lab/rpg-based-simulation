---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261218-PR-BATCHING-REPORT-CHECK
artifact_type: plan
tags: [ai, delivery, governance]
---

# Plan

Speed-up under #1093 7836193209 item 3 (lead GO 2026-12-22, after u24 confirmed C3b does not touch route.py). Report-only, with no blocking at any point. Base: origin/main 588b845a1 or later. It implements after TCK-20261222-MONITORING-CLOSE-WEEK-W51, on the same agent-working-implementer branch, and both ride one PR.

## Steps
1. `tools/gate_checks/post_close_check.py`:
   - Add `GAME_CODE_PREFIXES = ("src/", "frontend/", "data/", "docs/mechanics/", "docs/engine/", "docs/parity_ledger/", "docs/world_rules/")`, with a comment citing #1093 7836193209 item 6.
   - Add `is_game_code(path)`.
   - Add `BATCH_WINDOW_H = 24`.
2. `track_of(head_ref, changed, root)`, a pure function returning `(track | None, how)`:
   - First, the branch prefix: the longest domain name from `registries/session_roles.yaml` (`tools.sessions.roster.load_roster`), or the alias `aw` meaning agent-working, followed by `-` or `/`.
   - Else the `owned` route.py results over `changed`, if they name exactly one domain.
   - Else None.
   - `how` is `prefix` or `route`, and it is shown in the detail.
3. `_standalone_reason(body)`: the text after a line starting `Standalone:` (stripped, passed through `_safe`), or None.
4. `batching_line(ctx)`, the section "PR", label "batching (ride-along)". States, in this order:
   - `unknown (diff not readable)` when `ctx.changed` is None.
   - `NA (game code)` when any changed path is game code.
   - `unknown (no API access)` when there is no `api` or `repo`.
   - `unknown (pulls API <status>)` / `unknown (files API <status> on #n)` on a failed read.
   - `unknown (track)` when there is no track.
   - `pass (standalone: <reason>)` when this PR's body has `Standalone:`.
   - Otherwise count the other merged PRs with `merged_at` inside the window, the same track, no game code in their files, and no `Standalone:` in their body. `flag` if the count is 1 or more, with the detail listing up to 5 `#n` plus the track. Else `pass`.
   - Caps: reuse `OD12_MAX_PRS` and `OD12_FILES_LIMIT`. Over a cap gives `unknown (...)`, never `pass`.
   - The PR body comes from `GET /pulls/{pr_number}`. Other PRs' bodies come from the closed list.
   - The detail always ends with the known limit: "report-only; the 'only open PR on its track' exception is not visible after a merge".
5. `build`: append `batching_line(ctx)` after `od12_line`. Its own failures cannot change any other line. Wrap it like `route_report_line` (any exception gives `unknown (read failed: X)`).
6. `context_from_env`: no new env is needed (`HEAD_REF`, `PR_NUMBER`, `GITHUB_REPOSITORY` and the token already exist). Check that the job's token has `pull-requests: read`; OD-12 already uses the same endpoints.
7. delivery_process.md "PR Lifecycle", next to the ride-along rule, one sentence: "The close-check job reports a no-code PR when another no-code PR on its track merged in the last 24 h (report-only); a PR that must stand alone says why on a `Standalone: <reason>` line in its Review notes."
8. AC2 replay: a throwaway script is not committed. Write `tools/gate_checks/post_close_check.py replay --days 7` only if it stays under about 40 lines; otherwise use a script under the stored artifacts dir. Run it over the PRs merged in the 7 days before the run, using `gh api` read-only, and store the list as `replay.md` in the staging dir. It names #1161 and #1165 and says whether each is flagged, and why.

## Scope guards
- No blocking and no exit-code change. No change to the CI path filter or the draft skip. No change to route.py.
- No new durable state: the line is computed per run.
- Module-top imports only (ruff PLC0415). Run paths-guard and ruff before the push.

## Acceptance map
- AC1: fixture tests (test_plan.md T1-T8).
- AC2: replay.md.
- AC3: T8, plus `main` still returns 0.

## Question for the lead (before implement)
Q1, the known limit: after an earlier PR merged, the flag cannot tell "should have waited to ride" from "was the only open PR on the track". Options:
- (a) RECOMMENDED: keep the 24 h count as the ticket says and state the limit in the detail; `Standalone:` is the escape.
- (b) Count only PRs whose merge came after this PR was opened. These are the cases where both were open at once and could have been one PR. They need `created_at` from this PR, at no extra API cost, and they report fewer, sharper flags. But (b) would miss two PRs opened one after the other within an hour.
