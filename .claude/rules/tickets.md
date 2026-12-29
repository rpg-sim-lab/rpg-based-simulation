---
paths:
  - "agent-working/tickets/**"
---

# Ticket Format

**File name:** `TCK-YYYYMMDD-SHORT-SCOPE.md` (uppercase, hyphen-separated)

**Location:** `agent-working/tickets/inprogress/{ticket_id}.md` → `agent-working/tickets/done/{ticket_id}.md`

**Required sections (in order):**

```
---
status: active
layer: <engine|combat|economy|strategy|world|core|observability|performance|testing|simulation|guidelines|ai|architecture|misc>
authority: P1
audience: agent
ticket_id: TCK-YYYYMMDD-SHORT-SCOPE
phase: open
date: YYYY-MM-DD
tags: []
---

# TCK-YYYYMMDD-SHORT-SCOPE

## Title
## Status         (OPEN | INPROGRESS | BLOCKED | DONE)
## Tier           (hotfix | standard | epic)
## Type           (bug | feature | refactor | chore | repair)
## Priority       (P0 | P1 | P2 | P3)
## Route          (R0 | R1 | R2 | R3)
## Estimate       (files <n>; src <band>; layers <n>)
## Request Summary
## Scope
## Out of Scope
## Acceptance Criteria
## Related Tickets
## Related Docs
## Related Stored Artifacts
## Related Code Areas
## Assumptions / Open Questions
## Durable state, lifecycle and clocks
## Problem
## Approach
## Revert Path
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
```

`## Problem`, `## Approach` and `## Revert Path` feed the PR body (`tools/delivery/templates/pr_body.md`): a few lines each, the diff shows the rest; required from 2026-12-07, epic exempt. `## Route` and `## Estimate` are required on tickets dated 2026-12-14 or later, epic exempt; the close check reports and never blocks.

Frontmatter block is required as the first element. Fill `layer` and `tags` based on scope; leave `tags: []` if uncertain.

**`layer` is a hard allowlist**, not free text, and stays single-valued (never a list): every ticket/doc's `layer:` must already be registered in `registries/layer_registry.jsonl`, or `validate_frontmatter.py` rejects it. Before assigning `layer`, check `python3 tools/layer_registry.py list` — use an existing entry if it genuinely fits the ticket's subsystem; register a new one only if it doesn't, with `python3 tools/layer_registry.py add <layer> --note "why this layer exists"` (append-only: it cannot be renamed or removed once added). Use `misc` only if no real layer fits — never force-fit into `misc` when a genuine category is just missing from the registry; register the real one instead.

**Tags are a hard allowlist**, not free text: every tag on a ticket/artifact created on or after 2026-07-04 must already be registered in `registries/tag_registry.jsonl`, or `validate_frontmatter.py` rejects it. Before using a new tag, check `python3 tools/tag_registry.py list` and register it first if it is missing (append-only). How to register: `docs/guides/ticket_tagging.md` ("Registering a New Tag"); categories: `docs/guidelines/tag_taxonomy.md`.

`layer` is single-value; `tags` is multi-value. `## Tier`, `## Status` and `## Priority` are ticket-*body* fields, not frontmatter, validated by `tools/ticket_field_values.py`; values as in the template above, plus `EPIC_SCOPED` as a `## Status` for epic-tier tickets.

**Frontmatter `status`/`phase` must also agree with the ticket's location**: a ticket in `agent-working/tickets/done/` requires `status: historical` + `phase: done`; one in `agent-working/tickets/inprogress/` must never have `phase: done` (`docs/guidelines/frontmatter_schema.md`, ticket section).
