---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT
phase: open
date: 2026-12-20
tags: [ai, governance, delivery]
---

# Rule text draft (NOT applied)

Drafted for the C3 owner bundle; the planner takes it to the lead. Nothing in `docs/guides/delivery_process.md` or the cards is changed by this ticket.

## delivery_process.md, "Short path (R0, R1)", end of the paragraph (today: "a host slot is still asked for before any run")
Replace "a host slot is still asked for before any run" with:

> every local pytest, and every script that imports `src`, goes through the host queue (or `rpg_light.sh` for tests under `tests/tools` and `tests/static`): the seat files the ask with `host_ask.sh`, its planner (or `rpg-planner` for measure, sim, probe, behaviour and rpg-lane kits) approves, and the seat waits with `host_wait.sh` or `cli wait --max-wait`. No test run starts outside the queue.

## Cards (generated from `docs/guidelines/session_roles/`)
Planner cards add one line: "Approve a plain non-measure host job of your own seats with `python3 -m tools.sessions.host_queue.cli approve <qNN>`; a kit that runs measure, sim or probe steps, a behaviour kit with a cells stage, or any rpg-lane kit goes to rpg-planner."
Implementer cards replace the host-slot sentence with: "File every test or `src`-importing run with `host_ask.sh`; never run pytest outside the queue; on `waiting_host` stop the phase and report the qNN."

## rules_in_force row (to the lead)
One row: host runs go through the ported queue; planner approval path limited to plain non-measure jobs with a 60-minute job cap and `MemoryMax` 2G, checked statically at approval; standing per-phase approval expires within 24 h; prune deletes only after the owner approves its policy.

## Known gaps to name in the owner bundle
No runner-level timeout or `MemoryMax` in runner v5 (the cap is a static check at approval); no approval expiry or aging in v5; a runaway job holds the head of the line; the holder job id export and busy_gate v5-light move to C3b; per-job cwd and env allow-list to C3c; `lifetime` is read as long_lived until the headless-implementer ticket adds the roster field.
