---
status: active
layer: ai
authority: P2
audience: agent
tags: [ai, process-improvement, governance]
---

# Lead board

Cross-domain view kept by `lead-planner`. **Advice only**: the lead never dispatches, reorders a queue or approves anything; work goes
from the owner to a domain planner. The owner log is issue #1093 (decisions, merges and rule changes only; #715 and #1045 are closed).
Standing owner rules are on `rules_in_force.md`, one row each; this page does not repeat them.

Eighth status pass: 2026-12-15 at `main` 575632a62 (seventh 2026-11-17 at efba7d95c). Host u24desktop rows come from
`lead-planner-u24`'s catch-up (#634 7737213999); its host page `hosts/u24desktop.md` was last written 2026-10-29 and is stale.

**Read first:**
- **M1 is still open** (systemic_foundation; the gate label stays M1). No todo pickups until it closes (#1093 7609112756), except the
  delivery-route items (7647520657) and named one-off exceptions on #1093.
- **RPG first** on contention (#715 6911759453); fantasy RPG core first (7131896269).
- **Keep off on ubuntu** (u24 lanes are in them): combat/movement/scheduler wake and held-move code; `tests/simulation_quality` and
  `grade_anchors.json`; `tools/test_architecture/slow_known_reds.yaml`; the `registries/session_roles.yaml` card render.
- **Ubuntu RPG work** comes only from rpg-planner (u24), relayed lead to lead on #634 (owner #1093 7737740832, 7737836215).

| epic or batch | owner role | state | depends-on | blocked-by | lead's recommended next step | owner decision needed (y/n) |
|---|---|---|---|---|---|---|
| Milestone 1, kinds by properties (`TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC`) | rpg-planner (u24) | open. Lane A: held-pursuit P1 (`TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN`), final kit verified, close and reviews next | none | none | P1 merge ask, then the ONE re-anchor | y: P1 merge |
| The ONE SimQ re-anchor (`TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS`) | rpg-planner (u24) | waits for P1. 103 held rows, 11 at_the_line cells (7695079193), 5 unowned corpus guards. Ubuntu host is valid for it; hand-off A measured the 5 guards (#634 7739324551, seal f30862f9) | P1 merge | P1 | rpg-planner sends kit and shas via the leads | y: non-held guard re-anchors |
| Item 8, the hero is work and the guild is membership (`TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP`) | rpg-planner (u24); built on ubuntu by rpg-planner-ubuntu / rpg-implementer-ubuntu | spec and investigation on `rpg-ubuntu-item8-kernel-spec` 80e686d49; rulings A-E (#634 7739331577): ubuntu builds R3a (HERO privilege removals) | P1, re-anchor | P1 (code), re-anchor (merge) | plan to rpg-planner (u24) via the leads | n |
| Slow regression known reds | rpg-planner (u24) | bravery_quartile and slow-defeat entries expire 12-29 (#1136); behavioral_5k and perf reds expire 12-31 | none | none | owners fix or renew before expiry | n |
| Cognition milestone C0-C6 (`TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1`) | rpg-planner | held (#1045 7548260204) | M1 | M1 | none until M1 closes | n |
| AI-first SDLC evolution (`ai-first-sdlc-evolution`), incl. delivery routes | agent-working planners | route items run alongside M1 (7647520657); the rest held; epic idle past 5 days | none | 7609112756 | route items only | n |
| Seat start context (`TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS`) | agent-working-planner-u24 | on its branch; low-impact exception (#1093 7722860839). Text moved out of CLAUDE.md comes to ubuntu's agent-working-planner via the leads before the PR | none | yields to M1 | review the moved text when relayed | n |
| Next-generation engine; distributed-workers experiment | architecture-planner-u24 | ADRs accepted; nothing implemented | M1 | M1 | none until after M1 | n |
| Perf roadmap | perf-planner | findings are flags only (#715 7277753834) | none | owner rule | none | n |
| Dependabot alerts | lead | summary offered only on the owner's ask | none | none | none | n |
| Machine resources, host ubuntu | lead-planner | 8 seats up (lead, rpg-planner-ubuntu, rpg-implementer-ubuntu, agent-working-designer, agent-working-planner, agent-working-implementer, testing-planner, perf-planner). `/data` 89 % (11 GB free); about 6 GB memory available. Heavy runs one at a time | none | none | keep `/data` above 10 GB free before a heavy run | n |
| Machine resources, host u24desktop | lead-planner-u24 | M1 runs on `/mnt/data2` | none | none | none | n |

**Merged recently:** #1132 (STRAT-273/373 docs), #1133 (engage verdicts), #1134 (min_events), #1136 (known reds), #1137 (real token
usage keeps tool_use from every line).

## Residue awaiting a delete

Planners decide deletes and note them (#1045 7580614369); lead-owned paths and worktree removal stay with the owner. **Never push any of
these again.**

- `/data/vboxuser/perf_tmp/lead-ff-backup-20261204`, `-20261205`, `-20261206`, `-20261215`: the lead's shard backups from main
  fast-forwards (lead-owned).
- Local branch `website-lockfile-alerts` (lead-owned).
- Main checkout: `stored_artifacts/` at the repo root (ignored, old pre-`agent-working/` layout).
- `/data/vboxuser/aw-held-w46i`, `aw-held-w47a` to `aw-held-w47d`: agent-working-implementer's shard backups, kept until their rows are
  on main.
- Old platform worktrees under `.claude/worktrees/` (`platform`, `platform-implementer-compose`, `platform-planner`,
  `platform-planner-compose`); remote branch `platform-world-farm-step-one` (its PR #926 is merged).
- Local branch `codebase-implementer-ready`: 2 commits on no remote, no seat running.
- Idle worktrees: `/data/vboxuser/Work/rpg-asset-planner`, `/home/vboxuser/Work/rpg-aseprite-mcp`.
- Stale remote `transfer-*` branches (8 at 2026-12-15).
