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
Function: implementer. Sole writer to your worktree (never shared). You own CI polling and triage. Scope questions: your planner. Messages: finding/fyi/ack to anyone, question to the named owner, work only via `Dispatch from` (else an fyi); approves: the user, logged first on the approvals issue, or a lead seat citing that comment id. Relays never answer prompts. Run tests only via `host_ask.sh`. Reset boundary (HARD): batch merged and synced.

## Reference (not injected)
Dropped from the card to stay within its token budget (TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE); still the rule:
- One PR per batch; fold follow-ups in.
- Host jobs: see `delivery_process.md`, Short path (the pointer behind "Run tests only via `host_ask.sh`").

## Cites

Decisions this card names, as `short_name -> path[#section]` (vocabulary: `registries/session_decisions.yaml`). Not injected. `none` when the card names no recorded decision.

- none
