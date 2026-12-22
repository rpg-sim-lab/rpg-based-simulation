---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261218-PR-BATCHING-REPORT-CHECK
artifact_type: investigation
tags: [ai, delivery, governance]
---

# Investigation

Base: origin/main 588b845a1 (2026-12-22). Context scan: search_docs on the ride-along rule returned delivery_process.md "PR Lifecycle" and TCK-20261111-RIDE-ALONG-RULE-IN-DOCS. Then I read the code below.

## Where the line goes
- `tools/gate_checks/post_close_check.py` (957 lines) is the `close-check` job (`.github/workflows/test.yml`, `python3 -m tools.gate_checks.post_close_check ci`). `build(ctx)` returns `Line(section, label, state, detail)` rows, and `render` prints them. Every read failure becomes `unknown (...)`, and `main` always exits 0.
- The model is `od12_line(ctx, ids)`. It reads the API through `ctx.api` (GET-only `github_api(token)`), pages with `_paged`, and caps its work with `OD12_MAX_PRS = 50` and `OD12_FILES_LIMIT = 3000`. Tests inject a fake `Api` callable.
- `Context` already carries `head_ref`, `pr_number`, `repo`, `api` and `changed`. It does not carry the PR body. The `Standalone:` escape needs the body, read with one API call: `GET /repos/{repo}/pulls/{n}`.

## "No game code"
- The ticket names the item-6 list (#1093 7836193209): `src/`, `frontend/`, `data/`, `docs/mechanics`, `docs/engine`, `docs/parity_ledger`, `docs/world_rules`. Anything else, tests and tools included, is no game code for this line.
- `tools/test_architecture/ci_no_code_skip.py` is a different list: an allowlist for skipping CI lanes, where tools/ and tests/ changes count as code. Reusing it would make every tooling PR "code" and miss #1165 (a tests-only hotfix). So the line keeps its own item-6 prefix tuple, one constant, with a comment naming the source comment.

## Track
- `tools/sessions/route.py` reports `unowned` for `agent-working/tickets/**`, `agent-working/agent-monitoring/**`, `agent-working/stored_artifacts/**` and `docs/guides/**`. Those are exactly the files a no-code PR mostly holds. `tests/tools/**` is a `split` (rpg + agent-working). So route.py alone leaves most no-code PRs without a track. Example: #1161 changes monitoring shards and tickets only.
- Branch names start with the owning domain on almost every origin branch: rpg 96, testing 24, platform 5, perf 5, lead 5, aw 5 (an alias for agent-working), agent-working-*. The domain names in `registries/session_roles.yaml` are rpg, agent-working, codebase, testing, asset, perf, lead, platform and architecture.
- Decision: the track is the branch prefix, meaning the longest domain name (or the alias `aw` for agent-working) followed by `-` or `/`. Fallback: route.py over the changed files that it reports as `owned`, used only when they name exactly one domain. Otherwise the line is `unknown (track)`. Reason: the prefix is what seats actually use per track, it costs no API call for other PRs (their `head.ref` is in the pulls list), and route.py is wrong for the very files at issue.

## The other PRs
- `GET /repos/{repo}/pulls?state=closed&sort=updated&direction=desc` gives `merged_at`, `head.ref`, `number` and `body`. Keep merged PRs with `merged_at` inside 24 h of now, on the same track, and not this PR. Each one needs its file list (`/pulls/{n}/files`) to decide whether it is no-code, so the same caps as OD-12 apply. 24 h of merges is normally under 15 PRs.
- A PR whose body carries `Standalone: <reason>` in Review notes is not counted against a later PR either: it declared its exception.

## Known limit
- CLAUDE.md lets a PR stand alone when it is the only open PR on its track. After the earlier PR merged, the later one could not ride with it, so the flag cannot tell "should have waited" from "nothing to wait for". The line is a prompt to batch, report-only, and `Standalone:` is the escape. The plan sends this to the lead.

## Replay data
- #1161 (rpg-planner-filings-after-1157, merged 2026-12-18T10:08Z): tickets and monitoring only, so track rpg, no game code.
- #1165 (testing-state-digest-single-member, merged 2026-12-18T10:48Z): tests, tickets and monitoring, so track testing, no game code. Whether each would be flagged depends on another merge on its own track in the previous 24 h. The implementer computes this in the AC2 replay.
