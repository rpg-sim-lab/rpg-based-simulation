---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN
artifact_type: plan
tags: []
---

# Plan: a dead body takes no passive heal and never reads alive again

Outcome at close (2026-11-30): the three sites and the docs landed as planned. Two changes to the plan: the passive guard became the helper `_passive_health_step` (the first inline version pushed `_compute_entity_changes` over its health ceilings; no ceiling raised), and the law excludes OLD_AGE (designer correction 5d9495bf). Lines below that say "nothing run" were true when written.

Written before the work (2026-11-30, rpg-implementer-3). Nothing run yet on this branch (rpg-dead-body-no-heal, off main bb1e4a661, worktree /mnt/data2/rpg-wt/dead-body-no-heal). Source: the plan text bf3c4662 (inspected on main 6d7b8f93c), the designer ruling and owner yes #715 7281007424 item 2.

## Change sites
1. src/engine/apply.py passive branch (~:123-142): guard the hp part (heal, starving drain, alive rewrite) on `entity.combat.alive`; age, the lifecycle write and everything after keep running. Add one clause to the existing comment that already refuses this for `active`.
2. src/engine/patches.py ~:430: `alive=(new_combat.alive and new_hp > 0) if u_com.alive_set is None else u_com.alive_set`.
3. src/observability/hard_law_monitor.py: a second law id for a body with a death record and `combat.alive` True, a separate method and its own pass over the dirty ids before the inactive skip in `check_entities`. Lane A's zero-hp flag lives in the same file; a conflict goes to whoever merges second.
4. Docs in the same change: Bible ch02 (no rebirth), a Bug Fix divergence (next free number, checked at the last merge), the parity row for the death-authority family, the second law id in docs/observability/hard_law_monitor.md, known_limitations if a limit line applies.

## Not changed
Town heal and level-up writers, no hp reset to 0, explicit `alive_set=True`.

## Wording for (b)
"reachability through refine not shown: two tries did not exercise it, and the living control did not level up; the direct-apply test is the evidence." Never "inert".

## Order
Tests first and red on a scratch copy of main, then the three sites, then docs, then the gates. Host runs only after the planner gives a slot; own job R1 to R3 is its own S9 after the build.
