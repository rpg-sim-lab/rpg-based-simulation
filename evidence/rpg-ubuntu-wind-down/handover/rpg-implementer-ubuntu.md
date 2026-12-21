# Handover — rpg-implementer-ubuntu
Role: rpg-implementer-ubuntu · Domain/worktree: rpg / .claude/worktrees/rpg-ubuntu
Updated: 2026-12-21 (context over threshold; reset before 8b)
Reconciled against: main 32b0f076a, rules_in_force 2026-12-21 reread (newest row #1093 7709730784, 2026-12-15), newest #1093 seen 7891135926

## FIRST AFTER RESET (planner, before 8b; owner rule #715 7207747219: a one-off kit never goes into main)
R3a #1185 fix, no src/test change: (1) put analyze_r1.py, analyze_r2.py, extract.py (now at agent-working/stored_artifacts/TCK-20261215-.../evidence/ at 3e225482c; also /data/vboxuser/r3a-evidence/) on a new branch evidence/r3a-behaviour-kit with a SHA256SUMS; push it (never merged, never deleted). (2) One commit on #1185 deleting only those three scripts; update r1.txt/r2.txt if they name the scripts, investigation.md and the PR body evidence lines to cite the branch, its sha and the SHA256SUMS; r1.txt and r2.txt stay; re-render the body with pr_render. (3) Check whether the PR/investigation cites SimQ kit 0ac83f2f3; local branch evidence/r3a-simq-repin-kit holds it, not on origin: if cited, push it too and cite the same way. Wait for CI green, send planner the new head sha and the evidence branch shas. Then 8b. (The earlier "push nothing more to R3a" is overridden by this.) Switch branches only after committing the W52 shards on their own branch.

## NOW
- R3a PR #1185 open, head 3e225482c, CI green, MERGEABLE; planner + u24 reviewed (fixes R1-R3 done). Push nothing more unless the lead or u24 relays a change. Do not merge. Local-only commit on the R3a branch: the planner-review shard (90d7529a0 era; shards in agent-monitoring W52 untracked/modified: leave).
- 8b+JOIN: planner GO. Branch rpg-ubuntu-item8-stage-8b-guild-membership at 636a5cdb4 (origin/main 70eaba6e2 merged, one conflict resolved: checkpoint field-rule pin kept guilds + main's area_region_id, area_searches). Not pushed. Ticket TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH (todos/); plan in agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/ (8b, JOIN/C1).
  Planner brief: (2) move guild seeding out of WorldCompiler.compile into a module-level helper; raise no code-health ceiling (compile 503 lines, class 596, complexity 143); run make code-health right after the merge and after the extraction; measure and report compile length, class length, compiler.py cognitive complexity before the PR. (3) remaining: JOIN/C1, presenter, docs, tests incl. resolver fallback no-change test; name every world whose digest changes and why; next free divergence number from main at merge time (2.279 is taken by R3a; check main again). (4) run @slow of touched domains (at least tests/mechanic_scenarios) and list them; close ticket normally; push; PR via pr_render, no footer. Block on a permission denial: stop and tell planner. Send planner PR number + head sha.
  Asked planner (no answer yet): the ticket AC wants a decision-76-floor measurement and a re-pin of the 9 module worlds' SimQ cells after the ONE re-anchor; the brief omitted it.
- Planner answer (8b measurement, YES; ONE re-anchor is done on main): order = (1) finish code first (compiler extraction, JOIN/C1, presenter, docs, tests; report compile 503 / class 596 / complexity 143, no ceiling raise); (2) measure on the final code head; CONTROL = the main commit the branch last merged (if R3a has merged by then, merge main first so CONTROL includes it; if a later main merge forces re-merge after measuring, the measurement is stale: tell planner before re-running); (3) decision-76 floor, two arms: 3 worlds x 5 seeds x 5000 ticks per arm + every world holding an affected known entry; then re-pin the 9 module worlds' SimQ cells with attribution (pin only 8B-minus-CONTROL moves; hold drift off-anchor in both arms); CHECK2-style completeness check (read out/cells/*/cell.json, 137-style count); (4) BEFORE launching tell planner the world list, seed list, root dirs and expected wall time; planner tells lead when the host slot is taken; detach with setsid-in-script (not direct Bash setsid); write nothing inside a sealed run dir. Send planner the attribution table; planner rules on pins. Kit: /data/vboxuser/r3a-kit-build2/tools/rpg_measure/r3a_simq_repin (commit 0ac83f2f3), scripts /data/vboxuser/r3a-two-arms-2.sh, r3a-check.py, r3a-attribution.py as templates.
- Dirty: untracked W52 shard rpg-ubuntu-item8-stage-8b-guild-membership.tools.jsonl belongs to the 8b branch; commit it there, never on R3a. Run whole unit dirs (incl. tests/unit/core) of any behaviour changed, not touched files.

## NEXT
- 8b+JOIN (parked, branch rpg-ubuntu-item8-stage-8b-guild-membership @ b690aa7b3, plan in agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/ sections 8b, JOIN/C1; merge main first). Starts only when the planner sends it. Details of done/remaining steps: ticket TCK-20261216-A-GUILD-HALL-... and that plan.

## Seat rules
Owner rules: `agent-working/lead/rules_in_force.md`. Only this seat's own rules follow.
Env: PATH needs main checkout .venv/bin, PYTHONDONTWRITEBYTECODE=1, basetemp/TMPDIR on /data. Heavy runs one at a time (3G no-swap scope, taskset). Commit the W51 shard before a branch switch. Trailers on every commit (Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>, Claude-Session: https://claude.ai/code/session_01Hg6FgMBdm4n3Rsop452KrV). Sealed roots stay until the PR merges; delete nothing (scratch trees r3a-maintree, r3a-trialtree, *-tmp are mine, leftover).

## Lessons
- In a direct Bash call `setsid` forks and returns at once (rc 0, empty output): use systemd-run scope without setsid there.
- Focused "touched files" tests miss behaviour reds: run the whole unit dirs of the behaviour changed (engine, world, movement, pipeline, observability).
- rows_w*.jsonl omits the 2 pilot cells: read out/cells/*/cell.json.

## History
none

After any auto-compaction or reset, reread this note and rules_in_force.md before the next step.

## For u24 (host wind-down, 2026-12-21, owner decision #1093 7898379701)
- R3a PR #1185, branch rpg-ubuntu-r3a-hero-privilege-removals, head d5d5ec70c: CI green except one check pending at this write; MERGEABLE; not merged. Last commit deletes the 3 one-off scripts; the investigation and the PR body cite the evidence branch. SimQ kit is not cited by the PR, but is pushed anyway.
- Evidence branches (pushed, never merged): evidence/r3a-behaviour-kit 45cb2ba1b13f2deb7c7b3432c1efdb958910527b (tools/rpg_measure/r3a_behaviour_kit/ + SHA256SUMS); evidence/r3a-simq-repin-kit 0ac83f2f3362699e000f61edb5abbaea91ad6b76.
- 8b branch rpg-ubuntu-item8-stage-8b-guild-membership, pushed at b206d513588fa2dd6716960a3f49c850af0bb9ef (WIP park; merged main 70eaba6e2). Steps 1-4 done; compiler extraction, JOIN/C1, presenter, docs, tests, measurement and re-pin NOT done; the AC measurement has not run. Ticket TCK-20261216-A-GUILD-HALL-... Implementation Notes lists all of it. Nothing else to start.
- Older rpg-ubuntu-* branches: pushed by the planner, not me. Scratch trees on /data/vboxuser (r3a-*, park-8b worktree) are disposable.
