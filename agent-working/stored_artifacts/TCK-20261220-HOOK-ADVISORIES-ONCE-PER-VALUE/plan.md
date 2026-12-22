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

# Plan

Written at close, from what was done; it was not a plan read before the code.

1. One helper, `tools/sessions/advisory_once.py`, with a per-session sentinel outside the work tree; fail open.
2. Gate the disk line (value: whole free GB), the retro nudge (count), the week-close line (its text) and the note cap (name and 500-character band) through it. Leave every blocking hook alone.
3. Planner ruling 2026-12-22: rows only for prints, carrying the suppressed count; hashed values, 80 characters stored; time the retro hook before and after.
