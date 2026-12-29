---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-CLAUDE-MD-UNDER-200-LINES-AND-A-SHORTER-RULES-PAGE
artifact_type: investigation
date: 2026-12-29
tags: [process-improvement, governance]
---

# Investigation

## When a path rule loads (tested 2026-12-29, Claude Code 2.1.358, small model, one run each)
A temporary rule for one docs folder was put in a trusted worktree; the transcript shows whether it was loaded.

| How the file was read | Loaded |
|---|---|
| Read tool | yes |
| `cat` of one file in Bash | yes |
| `sed -n` of one file in Bash | yes |
| `cat` of two files in one command | no |
| Read tool inside a subagent | yes, in the subagent |

The official memory page adds: Edit and Write load it too, `sed -i` does not, and after a compaction a path rule is gone until a matching file is read again.
In a folder that is not trusted, a `claude -p` run loaded neither CLAUDE.md nor the rules.

## What follows
- Path rules carry the game document lists.
- A new ticket is written, not read, so the rule would come too late: CLAUDE.md keeps one line that says where the ticket format is, to read before writing one.
- The closing steps need a pointer in CLAUDE.md as well, because nothing is read that would load them.

## Rules page
- The page has a fixed form, checked by a tool: a table with id, rule, date and status, where a replaced row must name a row on the page. The compaction text is made from it in two outputs with a size limit each. Both must handle two pages.
- Replaced rows stay findable: the list of dropped ids goes into the ticket's stored artifacts, and the log issue holds the comments.
