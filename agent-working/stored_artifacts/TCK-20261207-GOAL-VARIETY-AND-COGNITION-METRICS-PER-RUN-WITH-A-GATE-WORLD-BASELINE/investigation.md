---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
artifact_type: investigation
tags: []
---

# Investigation

- The brief's goal-share script (goal_share.py, sha 8dfcc9ae…0874) drops each body's last open interval and divides by counted intervals; this tool closes it at death or the run end and divides by body-ticks, so shares differ by design (lead ruling).
- The A1 fixture chunk holds no directive and no cleared goal; those rules are tested on small synthetic replays.
- The gate's arm_child.py writes no replay chunks, so the baseline uses a one-off kit on evidence/goal-variety-baseline-kit.

## Correction after the first acceptance read (2026-12-07)

- The replay writes every optional update field: `null` means unchanged, `""` clears the current project (`src/engine/patches.py`).
- The first version read a null `target_purpose_set` as a cleared goal and gave 54.6% "no goal set" on the held FLW s42 replay.
- `target_purpose_set` is the purpose of a movement target (`src/core/navigation_purpose.py`), not the goal.
- Probe 3 on the same replay: a project is held for about 87% of body-ticks; the goal_share-style column reproduces the brief's section 2 numbers.

## Projects created vs ever current (held FLW s42 5000-tick replay)

- 17 `quest` projects created, 0 ever current; every other kind written was current at least once.
- Guild quests carry the string kind "quest" (`src/quests/generator.py`), which no goal kind matches. Filed as its own ticket.
- A follower's held project is its leader's objective kind (party sync). Filed as its own ticket.
