---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-ARTIFACTS-ONE-LOCATION
artifact_type: investigation
tags: [process-improvement, agent-monitoring]
---

# Investigation

## Current state
- Writers put plan, investigation and test plan in `staging_artifacts/<ticket>/`; close moves them to
  `stored_artifacts/<ticket>/` by hand or by the Finalize prompt in `implement-ticket.js`. No standalone move script exists
  in `tools/`, so the ticket's "existing move script" is that move step.
- Readers of closed tickets (registry, search index, artifact pages) read `stored_artifacts/` only. PR render, merge-ready,
  proof plan, closure recorder and cited-evidence already read both.
- Staging-only readers: four done checker checks (artifacts complete, frontmatter, tag drift, docs coverage) and the
  plan gate in `gate_cli.py`.
- `stored_artifacts/` and `staging_artifacts/` both route as unowned, so writing there early raises no boundary advisory.

## Reopened tickets
The stored folder keeps an earlier closure's files. Under the move flow a reopened ticket with no new files got a
report-only warning; the check now gives the same warning unless a required file differs from the merge base.

## Gaps found, not fixed here
- `.claude/settings.json`'s sidecar reminder matches `staging_artifacts/` paths, not `stored_artifacts/`; an edit under
  `tickets/` still triggers it. Settings are not edited by this seat.
- Agent cards, workflow prompts, skills and `CLAUDE.md` still tell writers to use `staging_artifacts/`. `CLAUDE.md` wording
  is one owner diff (TCK-20261220-CLAUDE-MD-RETIRE-WORDING); the writers switch with it.

## Docs Requiring Update
- `docs/guides/delivery_process.md` — where a ticket's artifacts live
