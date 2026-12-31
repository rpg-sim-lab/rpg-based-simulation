---
status: active
layer: ai
authority: P2
audience: agent
tags: [ai, process-improvement, governance]
---

# Lead board

Cross-domain view kept by `lead-planner`. **Advice only**: the lead never dispatches, reorders a queue or approves anything; work goes
from the owner to a domain planner. The owner log is `rpg-private#2` (decisions, merges and rule changes only; #715, #1045 and #1093 are closed).
Standing owner rules are on `rules_in_force.md`, one row each; this page does not repeat them.

Ninth status pass: 2026-12-26 at `main` 19770e06f (eighth 2026-12-15). Rows not touched in this pass: perf, host u24desktop;
`hosts/u24desktop.md` was last written 2026-10-29 and is stale.

**Read first:**
- **2026-12-27, `main` 5561bdd4c** (the table below is older): RPG work goes from the root to the leaves (#1093 8118261397) at a calm
  pace (8118871088). Selling and crafting wait. The character building design is approved (8122652005). Background workers have
  replaced the game and testing implementer seats (8096321376). The ubuntu host is being switched off tonight; its open RPG work is
  `TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES`, built and pushed, PR to come.
- **Milestone 1 (systemic_foundation) is closed** since 2026-12-25 on e5ba1823e, with its gaps listed (#1093 8066747749); the todo hold
  has ended. The next stage is the scored brain and ambitions; magic stays unplanned until it settles (7836525274).
- **RPG first** on contention (#715 6911759453); fantasy RPG core first (7131896269).
- **Keep off on ubuntu** (u24 lanes are in them): combat/movement/scheduler wake and held-move code; `tests/simulation_quality` and
  `grade_anchors.json`; `tools/test_architecture/slow_known_reds.yaml`; the `registries/session_roles.yaml` card render.
- **Ubuntu RPG work** comes only from rpg-planner (u24), relayed lead to lead on #634 (owner #1093 7737740832, 7737836215).

| epic or batch | owner role | state | depends-on | blocked-by | lead's recommended next step | owner decision needed (y/n) |
|---|---|---|---|---|---|---|
| Milestone 1, kinds by properties (`TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC`) | rpg-planner (u24) | closed by the owner 2026-12-25; closing docs merged (#1395) | none | none | none | n |
| Slow regression known reds | rpg-planner (u24), perf-planner | 4 entries left: behavioral_5k expires 2027-01-31, three perf ones 2027-02-28 | none | none | rebaseline behavioral_5k now that Milestone 1 is closed | n |
| Cognition milestone (`TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1`), slices in the order of #1093 8062534127 | rpg-planner, rpg-planner-ubuntu | scored brain switch-over merged (#1394, 19770e06f); the plans that waited for it start | none | none | partner PR, helpers, material PR, goods goal | y: merges |
| AI-first SDLC evolution (`ai-first-sdlc-evolution`), incl. delivery routes | agent-working planners | 12 of its tickets retired by the owner's to-do review (#1393, #1093 8067514804) | none | none | only what is left and saves time | n |
| Seat start context (`TCK-20261215-SEAT-START-CONTEXT-SHORTER-CLAUDE-MD-AND-HIDDEN-ROLE-CARDS`) | agent-working-planner-u24 | on its branch; low-impact exception (#1093 7722860839). Text moved out of CLAUDE.md comes to ubuntu's agent-working-planner via the leads before the PR | none | yields to M1 | review the moved text when relayed | n |
| Next-generation engine; distributed-workers experiment | architecture-planner-u24 | ADRs accepted; nothing implemented | none | none | after the scored brain, on the owner's word | n |
| Perf roadmap | perf-planner | findings are flags only (#715 7277753834) | none | owner rule | none | n |
| Dependabot alerts | lead | 6 open, all `domutils` in the docs website's build tools | none | upstream packages pin older majors | check whether an override builds | n |
| Machine resources, host ubuntu | lead-planner | 10 seats up with this one; one heavy job at a time, order by rpg-planner-ubuntu | none | none | none | n |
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
