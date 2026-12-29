---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-CLAUDE-MD-UNDER-200-LINES-AND-A-SHORTER-RULES-PAGE
artifact_type: plan
date: 2026-12-29
tags: [process-improvement, governance]
---

# Plan

## CLAUDE.md: where each removed passage stands now

| Passage | Now | How |
|---|---|---|
| After Work; Definition of Done | skill `closing-a-ticket` | word for word, without its three points on stopping |
| Three points on stopping (reset boundary, 250k, background worker) | stay in CLAUDE.md, "Stopping"; full wording in the reset boundary guide | shortened |
| A folder in `staging_artifacts/` moves at close | skill `closing-a-ticket` | shortened |
| Ticket Format (template, layer, tags, status) | `.claude/rules/tickets.md`, loads with any ticket | word for word |
| Authoritative Mechanics Rule, the lists of mechanics, engine, core and parity documents | `.claude/rules/game-laws-and-docs.md`, loads with game code, game data and those docs | word for word; the core of the rule stays |
| Graphify details (report, update, worktree link, registry) | agent working environment guide, "Using the graphify graph" | word for word |
| Tier table remarks, route line | delivery process guide, "Tier Routing" and "Delivery routes" | was there already |
| Which small changes ride in the next PR | delivery process guide, "PR Lifecycle" | was there already; one clause stays |
| Auto-invoke table | same triggers as a list | shortened |
| History of the sub-agent rule (three cases of 2026-08) | the rule stays, its history is cut | old text is in git |

## Rules pages
1. Two pages with the same table: the common one for every seat, the game one for rpg, testing and lead seats and whoever changes game code.
2. Replaced rows leave the table. A list "old id -> id that holds now" keeps each findable, and a note that cites an old id is still flagged.
3. Rows that said one thing in parts become one row: the compaction window (4 rows), the reset threshold (2 rows).
4. The decisions from #1093 8124563468 to 8177857682 that never reached the page are added.
5. The reminder at a start, the text after a compaction and the check for old notes use the pages of the seat. An unknown seat gets both.

## Protection
`.claude/rules/` and the closing skill join the list of governing paths, so a PR still shows such a change to the owner like a change of CLAUDE.md. The guard asks before an edit of them as it does for CLAUDE.md, and a background worker may not edit them.

## Order
Draft and tests; design read by agent-working-designer-u24; the lead reads the two rules pages; the owner sees both texts; PR; merge by the owner. Main checkout: after the merge the page there is replaced by the new one.

## Risk and way back
A seat may miss a moved rule. Every such case is written down; two cases of the same rule and it goes back. The whole change reverts with one commit.
