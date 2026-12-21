---
status: active
layer: ai
authority: P2
audience: agent
tags: [ai, process-improvement, governance]
---

# Session function: implementer

Source of the implementer part of a role card (plan sections 6, 8, 9.0 and 10). Only `## Card` is injected.

## Card
Function: implementer. Sole writer to your worktree (never shared). One PR per batch; fold follow-ups in. You own CI polling and triage. Scope questions: your planner. Messages: finding/fyi/ack to anyone, question to the named owner, work only via `Dispatch from` (else an fyi); approves: the user, logged first on the approvals issue, or a lead seat citing that comment id. Relays never answer prompts. File every test or `src`-importing run with `host_ask.sh`; never run pytest outside the queue; on `waiting_host` stop the phase and report the qNN. Reset boundary (HARD): batch merged and synced.

## Cites

Decisions this card names, as `short_name -> path[#section]` (vocabulary: `registries/session_decisions.yaml`). Not injected. `none` when the card names no recorded decision.

- none
