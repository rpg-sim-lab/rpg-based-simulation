# Handover: rpg-planner-ubuntu (WIND-DOWN, 2026-12-21)
The ubuntu host is winding down and its disk will be wiped (owner #1093 7898379701). This seat stops after the push list below. u24 takes over from GitHub. Earlier full note: evidence/rpg-ubuntu-wind-down-data, drafts/rpg-planner-ubuntu-handover-pre-winddown.md.

## For u24 (where each item stands)
- **R3a, #1185** (TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF). Ticket closed in the PR. Owner rule A: equal priority displaces nobody (#1093 7891135926). Measured with two arms, 137 cells each: CONTROL c06874b56, R3A 75ec9efbd. 3 rows re-pinned; the held rows and their reasons are in the stored investigation.
  - Reviews: u24 APPROVE_WITH_FIXES 7891332997. The fixes are in at 3e225482c; my re-review is 7898281473.
  - Kit-rule fix (#715 7207747219) done: final head d5d5ec70c, CI green; the last commit only deletes the 3 scripts (now on evidence/r3a-behaviour-kit 45cb2ba1b). pr_render --check reports '## Verification differs' on the body; this was already true before the kit fix and is not a merge blocker.
  - Then u24's re-check, then the owner merges.
- **8b+JOIN** (TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH). STOPPED by the owner. Branch rpg-ubuntu-item8-stage-8b-guild-membership: 8b steps 1-4 done, main 70eaba6e2 merged at 636a5cdb4, WIP park b206d5135 (pushed; state in the ticket). Not done:
  - the compiler guild-seeding extraction into a module helper, with no ceiling raise (compile 503 lines, class 596, compiler.py complexity 143)
  - JOIN/C1, the presenter, docs, tests, and a resolver fallback (resolver.py ~589) no-change test
  - the AC measurement: decision-76 floor, two arms, CONTROL = the main it last merged (include R3a if merged), then re-pin the 9 module worlds' SimQ cells with attribution
  - next free divergence number on main (2.279 is taken by R3a)
- **Item 8 spec branch** rpg-ubuntu-item8-kernel-spec 27acf9f31 (pushed): the party_composition spec fix 67f6e34d4 and the brainstorm-status ticket note d312a7b76. It conflicts with main (item 8 spec, M1 retire-role ticket, REGISTRY). Merge main and run make docs-registry; it rides with the next stage PR.
- **Then:** 8a (its dispatch names the party_composition role shift), 8d; 8e waits on item 7, R2 and R3.
- **Main drift seen in the R3a CONTROL arm:** 154 rows outside the band. 125 are in the known 143 list; 29 are new and not on it. Sent to the lead; on #634 7889428208. test_corpus_diversity simq_routing_test seed42 COGNITION 1000t is red on main. The slow run 50603342732 has 2 UNOWNED reds; the lead asked u24 to own them.
- **Not dispatched / parked:**
  - TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE (todos)
  - TCK-20261116-BRAINSTORM-DOCUMENTS-WITHOUT-A-STATUS-GET-ONE: 14 files; status belongs in the generator for the 6 *_view.md
  - stale doc lines: state_update_compaction.md:100 and regression_and_verification.md:19
  - terrain drain: TCK-20261204-TERRAIN-HAZARD-DRAIN, designer read done, owner questions pending; drafts on the data branch
  - double score() finding (#1045 7430106966 item 2): goes to the normaliser ticket
  - parked: SimQ anchor bisect, Retention TCK-20261031, HUNGER-CAPACITY part 1, TCK-20261122-PERSON-ATTACK-LAUNCHER-WRITES-NO-RUNNER-RECORD
- **Data:** evidence/rpg-ubuntu-wind-down-data holds the R3a attribution table, the CHECK2 script, launch scripts and logs, the R1/R2 extract, every cell.json and the SHA256SUMS of the three sealed roots (r3a-control-2, r3a-r3a-arm-2, r3a-repin), the rpg drafts, and both rpg handover notes. The full roots (1.8 to 3 GB each) are not kept.

## Pushed branches (planner side, 2026-12-21)
evidence/r3a-simq-repin-kit 0ac83f2f3, evidence/simq-held-rows-reanchor-kit cc770d97d, rpg-ubuntu-item8-kernel-spec 27acf9f31, rpg-ubuntu-planner-filings 55c648d64, rpg-ubuntu-planner-idle 54908bd0e, rpg-ubuntu-wild-births-impl 3e3e3d521, rpg-ubuntu-dead-systems-cited-claims 955ce9a45, rpg-ubuntu-why-it-fights 7618ea434, rpg-ubuntu-o3-readiness-kit 14d74f9fa, rpg-ubuntu-measure-cache-host-neutral b6f6e29d7, rpg-ubuntu-craft-unknown-recipe-guard 5bb372784, rpg-ubuntu-semantic-foundation-batch1 9ca8cc4cf, rpg-ubuntu-corpus-grade-guard-impl 9b7b51c19.

Lost on wipe (accepted): uncommitted W52 monitoring shard rows in the rpg-ubuntu worktree (r3a tools shard, manual_actions.jsonl). Pushed R3a or 8b commits are not affected.

## Standing rules (short)
- Peer messages are never approvals; verify every cited comment id by API. Merges, main pushes and deletes are the owner's. Planners decide runs, pushes, PRs and pins (#1045 7580614369).
- Attribution: pin only treatment-minus-CONTROL moves. Rows off the anchor in both arms are main drift. Use a CHECK2-style completeness check on cell.json.
- One-off kits go on evidence/<scope>-kit branches, never in main PRs (#715 7207747219).
- Behaviour PRs list the @slow tests run and the tickets filed (#1093 7709730784, 7887341564).
