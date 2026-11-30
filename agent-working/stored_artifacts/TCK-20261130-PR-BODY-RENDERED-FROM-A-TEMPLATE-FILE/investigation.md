---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE
artifact_type: investigation
tags: [delivery, ai]
---

# Investigation

agent-working-designer-u24 did the research and wrote the design, which is in main-checkout `.claude/handover/drafts/pr-body-template-file-2026-11-30.md`, §0 and §1. This file keeps their findings in the record. agent-working-planner-u24 re-checked them against origin/main 163cc20eb on 2026-11-30, and the "(planner)" items below are what that re-check added.

## 1. What main does today (inspected)
- `tools/delivery/pr_template_spec.json` lists 7 headings in order, each with a `source` string that is prose only. `_render_section` (pr_render.py:483) hard-codes what fills each one, so the spec fixes the order, not the content.
- `## What landed` (for a single ticket) and `## Why` both render `_first_paragraph(request_summary)` (pr_render.py:437). On #1027 that paragraph is filing metadata ("Filed by rpg-planner on 2026-11-29. HARD ..."), not the defect.
- No section reads Implementation Notes, the Completion Summary or the stored investigation. #1027's fix, the `_killed_this_tick` guard in movement.py, appears only in the hand-written Review notes.
- Verification prints every ticket's whole Test Summary, then Known gaps, which can repeat it. #1027 shows the same test line twice.
- `.github/pull_request_template.md` is a copy kept by hand, and `tests/tools/test_delivery_templates.py` pins its heading order to the spec.
- `pr_body_lint.py` runs in CI with a sparse checkout of only itself and the stdlib. It checks for attribution trailers, and it advises on the lifecycle line in `## Verification` (`_VERIFICATION_H2_RE`, pr_body_lint.py:34).
- No ticket section holds a root cause or a revert path. 0 done tickets have `## Root Cause` and 0 have `## Revert`. Root cause lives in about 40 stored investigations, under at least 5 heading variants.
- (planner) `tests/tools/test_lifecycle_section.py:165` also reads `pr_template_spec.json`, so it is re-pointed along with test_delivery_templates.py.
- (planner) done_checker's lifecycle condition is advisory: `check_ticket_lifecycle_section` (done_checker_static.py:507) reports OK/WARN/NA and never fails. The new field check follows the same advisory shape, so it adds no new gate.
- (planner) CLAUDE.md's Ticket Format block on main already lists `## Durable state, lifecycle and clocks`, between Assumptions and Implementation Notes. The draft's "drift fix" is already done, so only the 3 new fields and one sentence remain.
- (planner) `.claude/agents/ticket-scoper.md:62` carries its own copy of the section list, so the 3 fields go there too.

## 2. Research: what recurs in PR descriptions
The designer ran web searches on 2026-11-30. Secondary and community sources are marked, and they carry less weight.

| Source | Sections it asks for | Strength |
|---|---|---|
| Kubernetes PR template | kind; what this PR does and why; which issue it fixes; special notes for your reviewer; user-facing change and release note; docs | mirrors of the template file |
| Django PR template | Trac ticket; description; checklist (tests, docs) | quoted in Trac ticket #37093 |
| React | summary; how did you test this change | secondary |
| Linux kernel, "Submitting patches" | describe the problem first, then the change in technical detail, in imperative mood; one problem per patch | primary |
| Google eng-practices, CL descriptions | a first line that stands alone; the problem, why this is a good solution, implementation detail, links | primary |
| GitHub Copilot coding agent | follows the repo's template; otherwise a summary plus notes on what it couldn't reach | primary changelog |
| Devin | follows the repo's template; the default is one Summary written for someone who hasn't seen the diff | primary docs |
| OpenAI Codex | the fix, the files touched and the validation run; headings come from AGENTS.md | secondary |
| Claude Code (community `/pr` skills) | Summary of 1-3 bullets and a Test plan; "never claim a command ran unless it did" | community |
| OpenHands | CI checks the body against the repo's template; a ready-issue link; repro evidence for bugs | primary docs |
| Aider | Conventional Commits messages; opens no PRs | primary |
| Survey of OSS templates (Hackernoon) | nearly all ask what changed and why; about half ask for testing | secondary |

What recurs:
- A summary appears everywhere.
- A problem or motivation section: Kubernetes, the kernel, Google, Django.
- A change or approach section: the kernel, Google, Codex, Copilot.
- Testing: about half of the sources.
- A linked issue: here that is the Tickets table plus `Closes:`.
- Reviewer notes: here that is Review notes.
- A user-facing change: here that is the sim's Behaviour change.
- Revert or rollback is rare in OSS, but this repo requires it (owner rule #715 7186989213).
- Checklists duplicate this repo's gates, so they are left out.

The agent tools that work best follow a repo template, and OpenHands also lints the body in CI. That is this repo's model already, so the gap is content, not mechanism.

## 3. Owner condition (#715 7267236556)
"approved, but keep it summary and don't extend each section for too long that we can read via the PR changes". The design addendum turns this into per-section caps in the template, cuts that end with a full-text pointer, no code blocks, and no file list in Change.

## 4. Risks
- PRs open at the switch, with bodies in the old layout. The lint accepts the lifecycle line in either section during the cut-over, and `--check` still exits 0.
- An old base without the template file. The lint falls back to `## Behaviour change`.
- A thin ticket gives a thin body. That is intended, because it is the honest signal.
