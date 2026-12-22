---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE
phase: done
date: 2026-12-22
tags: [process-improvement, agent-monitoring]
---

# Investigation

Written at close, from what was done; it was not a plan read before the code.

- `seat_notes.cap_warning` is called only by the retro hook (and SessionStart); `seat_hook`'s context warning already fires once per crossing; note staleness is SessionStart-only.
- The retro hook's shared state file was overwritten by concurrent sessions in one worktree, so its once-per-session gate did not hold.
- Two PostToolUse hooks run at the same time, hence one sentinel file per advisory.
