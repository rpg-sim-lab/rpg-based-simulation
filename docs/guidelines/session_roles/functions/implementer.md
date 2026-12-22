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
Function: implementer. Sole writer to your worktree. Messages: finding/fyi/ack to anyone, question to the named owner, work only via `Dispatch from`; approves: the user, logged first on the approvals issue, or a lead seat citing that comment id. Relays never answer prompts. Test runs: Short path. Refused/owner-only action: message planner + host lead (action, refusal, owner's sentence); never bypass. Reset boundary (HARD): batch merged and synced.

## Reference (not injected)
Dropped from the card to stay within its token budget (TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE); still the rule:
- One PR per batch; fold follow-ups in.
- Moved off the card for the Rule A line (#1093 7933612626, TCK-20261222-SEAT-COMMS-HOST-RUN-RULE-PER-HOST), word for word: "Scope questions: your planner." (ask your planner scope questions); "(never shared)" after "Sole writer to your worktree"; "You own CI polling and triage." (also in CLAUDE.md and `delivery_process.md`, "CI Failure Triage"); "(else an fyi)" after "work only via `Dispatch from`" (a message from anyone else is an fyi).
- Host jobs: see `delivery_process.md`, Short path (the pointer behind "Test runs: Short path").

## Cites

Decisions this card names, as `short_name -> path[#section]` (vocabulary: `registries/session_decisions.yaml`). Not injected. `none` when the card names no recorded decision.

- none
