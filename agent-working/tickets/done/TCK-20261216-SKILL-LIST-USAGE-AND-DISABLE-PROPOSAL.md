---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL
phase: done
date: 2026-12-16
tags: [skills, agent-monitoring, process-improvement]
---

# TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL

## Title
Measure which listed skills seats actually use, and propose which ones to disable

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R2

## Estimate
files 4; src 0; layers 0

## Request Summary
Owner decision #1093 7766804582 item 1 (2026-12-16, asked by lead-planner-u24): "file it now". The SEAT-START-CONTEXT plan (b9ea3b83f, investigation) measured a fresh seat at about 61-65k tokens. The skill list is about 30.1k chars (about 10k tokens), the largest part after CLAUDE.md, and it is outside that ticket. Many listed skills (documents, pptx, xlsx, browser, widgets, morning brief and others) come from the user or from plugins, and rpg seats likely never use them. Filed by agent-working-planner-u24.

## Scope
1. A read-only report: one row per skill in a fresh seat's skill list. Each row gives:
   - the source: project `.claude/skills`, user `~/.claude/skills`, a plugin (named), or built-in;
   - the number of characters its entry adds to the list;
   - its uses in the last N days (default 30) across every seat's transcripts on this host, counted in every channel: `Skill` tool calls by skill name, user slash commands (`<command-name>` rows), and skills loaded by workflows or agents where the transcript shows it;
   - the date of its last use, and the seats that used it.
   Reuse the transcript reader in `tools/agent-monitoring/real_token_usage.py` and the existing skill-usage tooling (`skill_usage_metric.py`, the retro's `covered_by_other_channel` from TCK-20260927-RETRO-SKILL-FLAG-BLIND-TO-OTHER-CHANNELS), not a third parser.
2. A disable proposal: the skills with no use in the window. For each, the exact way to disable it (which settings file and key, or plugin toggle) and the characters it saves. Group the proposal by source, so the owner can answer per group.
3. Run it once on u24, and record the table and the proposal in the ticket.

## Out of Scope
Changing any setting, plugin or skill file. Every disable is a settings change and needs its own owner yes through lead-planner-u24 (#1093 7766804582); it is applied after this ticket, never by it. Project skills that are routed by tags (the tag registry) are not proposed for disabling on a zero count alone. Ubuntu's host: optional rerun, not required.

## Acceptance Criteria
1. The report lists every skill in a fresh seat's list, with source, chars, uses, last use and seats. Its total of chars matches the measured skill-list size within 5%.
2. Uses are counted from all three channels. A test covers each channel with a fixture transcript, and a skill used only by slash command is not proposed.
3. The proposal names, for each skill, the exact setting that disables it and the chars it saves, and it changes nothing.
4. The u24 run's table and proposal are in the ticket; the PR states the total proposed saving in chars and tokens.

## Related Tickets
TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS (source measurement), TCK-20260805-SKILL-USAGE-METRIC, TCK-20260810-SKILL-USAGE-RETRO-TRACKING, TCK-20260927-RETRO-SKILL-FLAG-BLIND-TO-OTHER-CHANNELS, TCK-20261212-REAL-TOKEN-USAGE-DROPS-TOOL-USE-ON-LATER-TRANSCRIPT-LINES (#1137). overlap scan: none duplicate (search_docs 12-16: the earlier skill metrics count monitoring rows for the retro, not the start-context cost or disables).

## Related Docs
docs/agent-monitoring/README.md ("Skill Usage Metric"), docs/plans/agent_infrastructure/session_layer_working_process.md.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20260805-SKILL-USAGE-METRIC/, agent-working/staging_artifacts/TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS/investigation.md (on the seat-start-context branch until it lands).

## Related Code Areas
tools/agent-monitoring/{real_token_usage,skill_usage_metric,generate_retro}.py, tests/tools/.

## Assumptions / Open Questions
- A skill's list entry size is read from the seat's first-message system text, or from its SKILL.md description, whichever the plan shows matches the real list.
- The 30-day window may miss seasonal skills (for example, the retro skill). The proposal lists each skill's last use so the owner can judge.

## Durable state, lifecycle and clocks
N/A: no src change. The report reads transcripts and writes only its output file.

## Problem
Every seat carries about 10k tokens of skill descriptions on every message, and no one knows which skills are used.

## Approach
Count real uses per skill from transcripts, across all channels, and list the unused ones with the exact disable for each, for the owner to decide.

## Revert Path
Revert the PR; nothing else changes.

## Implementation Notes
Run on u24, 2026-12-22, `--days 30`. **Nothing was changed; every disable below is the owner's decision.**

- The list is the newest one (65 entries, 26,739 chars). Recent seats' lists are 26.7k-27.2k chars. The ticket's "about 30.1k" (12-16 measurement) is about 11% higher than today's list and was not reproduced; AC1 is met against the list the run read (26,740 parsed).
- Proposal: 58 of 65 entries, 24,818 chars, about 8,272 tokens at 3 chars per token. 15 synced claude.ai skills are 11,149 of it and 19 built-ins 9,222.
- Zero use in 30 days is not proof of no value: `code-review`, `security-review` and the retro are occasional by nature.
- Not documented by Claude Code: `skillOverrides` for built-in names other than the docs' example, for `anthropic-skills:` names, and for workflow entries. Try one before relying on it.
- After `syncClaudeAiSkills: false` (#1093 7939178923), 2026-12-22: a new `claude -p` process at 06:07Z listed 0 synced skills, while a `/clear` in an old process still listed 15 (agent-working-planner-u24). The first interactive relaunch seen (agent-working-implementer-u24) listed 0 synced skills, 50 entries (65 minus the 15).

Report: skill list of 2026-12-22: 65 entries, 26740 chars parsed, 26739 chars in the listing. Uses since 2026-11-22.

| skill | source | chars | uses (tool/slash/loaded) | last use | seats |
|---|---|---|---|---|---|
| dataviz | built-in | 1448 | 0 (0/0/0) | - | - |
| code-review | built-in | 1369 | 0 (0/0/0) | - | - |
| claude-api | built-in | 1185 | 0 (0/0/0) | - | - |
| anthropic-skills:docs | synced (claude.ai) | 1030 | 0 (0/0/0) | - | - |
| anthropic-skills:google-workspace | synced (claude.ai) | 992 | 0 (0/0/0) | - | - |
| anthropic-skills:pptx | synced (claude.ai) | 986 | 0 (0/0/0) | - | - |
| anthropic-skills:xlsx | synced (claude.ai) | 974 | 0 (0/0/0) | - | - |
| anthropic-skills:computer-use | synced (claude.ai) | 968 | 0 (0/0/0) | - | - |
| anthropic-skills:docx | synced (claude.ai) | 960 | 0 (0/0/0) | - | - |
| anthropic-skills:built-in-browser | synced (claude.ai) | 855 | 0 (0/0/0) | - | - |
| anthropic-skills:iphone-widget-builder | synced (claude.ai) | 850 | 0 (0/0/0) | - | - |
| anthropic-skills:chrome-browser | synced (claude.ai) | 787 | 0 (0/0/0) | - | - |
| anthropic-skills:android-widget-builder | synced (claude.ai) | 784 | 0 (0/0/0) | - | - |
| update-config | built-in | 708 | 0 (0/0/0) | - | - |
| anthropic-skills:deep-research | synced (claude.ai) | 605 | 0 (0/0/0) | - | - |
| claude-in-chrome | built-in | 548 | 0 (0/0/0) | - | - |
| schedule | built-in | 464 | 0 (0/0/0) | - | - |
| claude-approvals | built-in | 463 | 0 (0/0/0) | - | - |
| anthropic-skills:pdf | synced (claude.ai) | 462 | 0 (0/0/0) | - | - |
| doc-coauthoring | project skill | 448 | 0 (0/0/0) | - | - |
| frontend-design | project skill | 419 | 0 (0/0/0) | - | - |
| steward | built-in | 403 | 0 (0/0/0) | - | - |
| ship-local | built-in | 400 | 0 (0/0/0) | - | - |
| run | built-in | 369 | 0 (0/0/0) | - | - |
| anthropic-skills:morning | synced (claude.ai) | 368 | 0 (0/0/0) | - | - |
| graphify | user | 366 | 0 (0/0/0) | - | - |
| agent-monitoring-retro | project skill | 364 | 1 (1/0/0) | 2026-12-07 | lead-planner-u24 |
| anthropic-skills:skill-creator | synced (claude.ai) | 354 | 0 (0/0/0) | - | - |
| cognition-strategy | project skill | 353 | 0 (0/0/0) | - | - |
| loop | built-in | 345 | 0 (0/0/0) | - | - |
| combat-mechanics | project skill | 295 | 1 (1/0/0) | 2026-12-14 | rpg-implementer-2 |
| systems-economy | project skill | 289 | 0 (0/0/0) | - | - |
| progression-entities | project skill | 285 | 0 (0/0/0) | - | - |
| code-craft | project skill | 283 | 2 (2/0/0) | 2026-12-22 | agent-working-implementer-u24, testing-implementer-2 |
| observability | project skill | 283 | 0 (0/0/0) | - | - |
| plugin-authoring | built-in | 276 | 0 (0/0/0) | - | - |
| simq-dev | project skill | 271 | 1 (1/0/0) | 2026-12-14 | rpg-implementer |
| workflow-authoring | built-in | 253 | 0 (0/0/0) | - | - |
| debugging-strategies | project skill | 250 | 0 (0/0/0) | - | - |
| keybindings-help | built-in | 249 | 0 (0/0/0) | - | - |
| python-performance-optimization | project skill | 233 | 0 (0/0/0) | - | - |
| api-design-principles | project skill | 226 | 0 (0/0/0) | - | - |
| python-testing-patterns | project skill | 226 | 0 (0/0/0) | - | - |
| brainstorming | project skill | 216 | 0 (0/0/0) | - | - |
| eval-builder | built-in | 202 | 0 (0/0/0) | - | - |
| backend-testing | project skill | 192 | 0 (0/0/0) | - | - |
| fewer-permission-prompts | built-in | 192 | 0 (0/0/0) | - | - |
| simplify | built-in | 189 | 0 (0/0/0) | - | - |
| architecture | project skill | 188 | 0 (0/0/0) | - | - |
| anthropic-skills:import-memory | synced (claude.ai) | 174 | 0 (0/0/0) | - | - |
| prompt-builder | project skill | 133 | 0 (0/0/0) | - | - |
| propose-simulation-enhancements | project workflow | 131 | 0 (0/0/0) | - | - |
| update-knowledge-store | project workflow | 119 | 0 (0/0/0) | - | - |
| register-simulation-result | project workflow | 118 | 0 (0/0/0) | - | - |
| investigate-simulation-result | project workflow | 117 | 0 (0/0/0) | - | - |
| prepare-simulation-execution | project workflow | 114 | 0 (0/0/0) | - | - |
| compact-simulation-result | project workflow | 113 | 0 (0/0/0) | - | - |
| test-driven-development | project skill | 107 | 0 (0/0/0) | - | - |
| generate-simulation-setup | project workflow | 102 | 0 (0/0/0) | - | - |
| security-review | built-in | 91 | 0 (0/0/0) | - | - |
| init | built-in | 68 | 0 (0/0/0) | - | - |
| implement-ticket | project skill | 37 | 0 (0/0/0) | - | - |
| create-tickets | project skill | 33 | 0 (0/0/0) | - | - |
| implement-epic | project skill | 33 | 0 (0/0/0) | - | - |
| simq-audit | project skill | 25 | 0 (0/0/0) | - | - |

### Disable proposal: 58 skills, 24818 chars (about 8272 tokens)

`"user-invocable-only"` in place of `"off"` also removes the entry and keeps `/name` for the owner.

#### built-in: 19 skills, 9222 chars
- dataviz (1448): `skillOverrides`: `{"dataviz": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- code-review (1369): `skillOverrides`: `{"code-review": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- claude-api (1185): `skillOverrides`: `{"claude-api": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- update-config (708): `skillOverrides`: `{"update-config": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- claude-in-chrome (548): `skillOverrides`: `{"claude-in-chrome": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- schedule (464): `skillOverrides`: `{"schedule": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- claude-approvals (463): `skillOverrides`: `{"claude-approvals": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- steward (403): `skillOverrides`: `{"steward": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- ship-local (400): `skillOverrides`: `{"ship-local": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- run (369): `skillOverrides`: `{"run": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- loop (345): `skillOverrides`: `{"loop": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- plugin-authoring (276): `skillOverrides`: `{"plugin-authoring": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- workflow-authoring (253): `skillOverrides`: `{"workflow-authoring": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- keybindings-help (249): `skillOverrides`: `{"keybindings-help": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- eval-builder (202): `skillOverrides`: `{"eval-builder": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- fewer-permission-prompts (192): `skillOverrides`: `{"fewer-permission-prompts": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- simplify (189): `skillOverrides`: `{"simplify": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- security-review (91): `skillOverrides`: `{"security-review": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)
- init (68): `skillOverrides`: `{"init": "off"}` in settings.json (not documented for this name; `disableBundledSkills: true` drops all bundled)

#### project skill: 16 skills, 3267 chars
- doc-coauthoring (448): `skillOverrides`: `{"doc-coauthoring": "off"}` in `.claude/settings.json`
- frontend-design (419): `skillOverrides`: `{"frontend-design": "off"}` in `.claude/settings.json`
- cognition-strategy (353): `skillOverrides`: `{"cognition-strategy": "off"}` in `.claude/settings.json`
- systems-economy (289): `skillOverrides`: `{"systems-economy": "off"}` in `.claude/settings.json`
- progression-entities (285): `skillOverrides`: `{"progression-entities": "off"}` in `.claude/settings.json`
- observability (283): `skillOverrides`: `{"observability": "off"}` in `.claude/settings.json`
- python-testing-patterns (226): `skillOverrides`: `{"python-testing-patterns": "off"}` in `.claude/settings.json`
- brainstorming (216): `skillOverrides`: `{"brainstorming": "off"}` in `.claude/settings.json`
- backend-testing (192): `skillOverrides`: `{"backend-testing": "off"}` in `.claude/settings.json`
- architecture (188): `skillOverrides`: `{"architecture": "off"}` in `.claude/settings.json`
- prompt-builder (133): `skillOverrides`: `{"prompt-builder": "off"}` in `.claude/settings.json`
- test-driven-development (107): `skillOverrides`: `{"test-driven-development": "off"}` in `.claude/settings.json`
- implement-ticket (37): `skillOverrides`: `{"implement-ticket": "off"}` in `.claude/settings.json`
- create-tickets (33): `skillOverrides`: `{"create-tickets": "off"}` in `.claude/settings.json`
- implement-epic (33): `skillOverrides`: `{"implement-epic": "off"}` in `.claude/settings.json`
- simq-audit (25): `skillOverrides`: `{"simq-audit": "off"}` in `.claude/settings.json`

#### project workflow: 7 skills, 814 chars
- propose-simulation-enhancements (131): `skillOverrides`: `{"propose-simulation-enhancements": "off"}` in `.claude/settings.json` (not documented for workflows)
- update-knowledge-store (119): `skillOverrides`: `{"update-knowledge-store": "off"}` in `.claude/settings.json` (not documented for workflows)
- register-simulation-result (118): `skillOverrides`: `{"register-simulation-result": "off"}` in `.claude/settings.json` (not documented for workflows)
- investigate-simulation-result (117): `skillOverrides`: `{"investigate-simulation-result": "off"}` in `.claude/settings.json` (not documented for workflows)
- prepare-simulation-execution (114): `skillOverrides`: `{"prepare-simulation-execution": "off"}` in `.claude/settings.json` (not documented for workflows)
- compact-simulation-result (113): `skillOverrides`: `{"compact-simulation-result": "off"}` in `.claude/settings.json` (not documented for workflows)
- generate-simulation-setup (102): `skillOverrides`: `{"generate-simulation-setup": "off"}` in `.claude/settings.json` (not documented for workflows)

#### synced (claude.ai): 15 skills, 11149 chars
- anthropic-skills:docs (1030): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:google-workspace (992): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:pptx (986): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:xlsx (974): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:computer-use (968): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:docx (960): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:built-in-browser (855): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:iphone-widget-builder (850): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:chrome-browser (787): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:android-widget-builder (784): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:deep-research (605): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:pdf (462): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:morning (368): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:skill-creator (354): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)
- anthropic-skills:import-memory (174): `syncClaudeAiSkills: false` in `~/.claude/settings.json` (all synced skills; a per-skill override for this prefix is not documented)

#### user: 1 skills, 366 chars
- graphify (366): `skillOverrides`: `{"graphify": "off"}` in `~/.claude/settings.json`

Not proposed, no use but routed by ticket tags: debugging-strategies, python-performance-optimization, api-design-principles.
Used but not in this list: none.

## Test Summary
`rpg_light.sh` run of `tests/tools/test_skill_list_report.py`: 12 passed (fixture transcripts, one per channel; slash-only use is not proposed). `ruff check` on the two new files passed. The u24 run took about 13 s.

## Files Changed
- `tools/agent-monitoring/skill_list_report.py` (new)
- `tests/tools/test_skill_list_report.py` (new)
- `docs/agent-monitoring/README.md`

## Completion Summary
Read-only report tool added and run once on u24; the table and grouped disable proposal are above. The owner's per-group yes goes through lead-planner-u24 (#1093 7766804582).
