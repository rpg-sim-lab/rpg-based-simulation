# Handover: rpg-planner-ubuntu
Reconciled against: origin/main c06874b56, 2026-12-20; rules_in_force 5ac6f088c (plus #1093 7836193209, 7883066824, 7881373782, 7881864527)
## RESUME HERE (2026-12-20, host pause over) - this replaces the 12-17 section below where they differ
- R3a: BOTH ARMS DONE 12-20 22:28, clean, sealed (r3a-control-2 = c06874b56, r3a-r3a-arm-2 = 75ec9efbd, kit 0ac83f2f3). Table /data/vboxuser/r3a-attribution.tsv. RULED: pin 3 rows (swamp_border s42 200t ECONOMY 0.1466, unit_selfmodel_pilot s123 200t NARRATIVE 0.2083, s456 200t AGENCY 0.4200), all else held. Impl has the ruling: second k0 runs for the 3 keys, pins, pre-push set + @slow mechanic_scenarios, close, push, open the PR, report PR# and head.
- SEAT RESET at 250k context, 12-20 late. Two replies may have arrived during the reset: impl's head sha after the A/B test fixes (verify: kernel_runs.jsonl moved only in lifecycle_full_coverage_world, unit_corpus.jsonl byte-identical, no src/observability diff), and u24's tie-break answer via the lead. If neither is visible, ask rpg-implementer-ubuntu and lead-planner. If A: impl records the ruling, rewords the AC and spec line, closes, pushes, opens the PR. The PR body must also disclose what my ruling message listed (it is in impl's inbox; the facts are in r3a-attribution.tsv and the ticket).
- A/B test fixes committed at 826762b36 (local); impl is resetting too. I gave GO for a third yield test (test_movement_spatial_regression.py::test_yielding_recovery, same fix) and any other HERO-over-MONSTER yield test. Waiting for its head sha. 3 environment-only failures accepted, to be named in the PR.
- 12-21: R3a PR #1185 at 3e225482c; my re-review 7898281473. Lead found a kit-rule miss (#715 7207747219): 3 scripts in stored_artifacts/.../evidence must move to evidence/r3a-behaviour-kit (+ push evidence/r3a-simq-repin-kit if 0ac83f2f3 is cited); impl (resetting) does it first, then 8b. NEXT: new head sha -> check delete-only + citations -> send to lead for u24 re-check. 8b at 636a5cdb4: code, 503/596/143 measures, then decision-76 two-arm + 9 module-world re-pin (impl tells me worlds/seeds/roots/time before launch -> tell lead).
- Attribution and main drift sent to the lead (29 rows off-anchor on main beyond the 143 list; slow run 50603342732 red on 2 UNOWNED simq_routing COGNITION tests and test_behavioral_5k alive_avg 6.7 vs 18.3).
- I OWE: review R3a's PR; send its number to the lead for u24's review; send testing-planner the PR number (7 allowlist rows).
- NEXT after R3a's PR is open: dispatch 8b+JOIN from b690aa7b3 (merge main first; conflict only in test_checkpoint_group_fields.py; next free divergence number after 2.210). Not while an arm is live.
  - 8b merge notes (lead, 12-20), put in the 8b dispatch: u24 lane B changes src/worldbuilding/compiler.py (declared-population sum moved to a module helper, sense check beside _assert_region_references_resolve, ceilings kept at 503/596). Keep both sides. 8b adds 7 lines to WorldCompiler.compile, which is at its line ceiling on c06874b56, and adds complexity (142 of 143). My decision: 8b extracts the guild seeding into a module helper in any case, no ceiling raise, so it need not wait for lane B; run `make code-health` right after the merge. The lead tells me when lane B lands.
- docs/REGISTRY.yaml is untracked since #1171 (keep the deletion); the merge driver is gone. q92: NO FINDING on #1158.
- My kernel-spec branch 3384c3093 conflicts with main (item 8 spec, M1 retire-role ticket, REGISTRY). Not synced; do it with the next stage PR.
## STATE 2026-12-17 (host pause; superseded where the section above differs)
- HOST PAUSE: the owner paused ubuntu after the current tasks. At the stop: the R3a CONTROL arm PILOT was running (pid 589406, root /data/vboxuser/r3a-control) and I told impl to stop it. The CONTROL root is VOID; the R3A arm was never launched. Nothing pinned.
- FIRST AFTER RESTART: reread this note and rules_in_force; fetch; check main (was d7d6e8243) and u24's q92 verdict on #1158 (via lead). If main moved, impl re-merges into R3a. Then GO from me: CONTROL arm, then R3A arm, fresh roots (do not reuse r3a-control).
- R3a state:
  - Branch rpg-ubuntu-r3a-hero-privilege-removals, R3A head 4e3a81040 (= R3a cd526dde5 + main d7d6e8243, clean, local); branch tip fb5bc1e94 (+ shards, safe stop). r3a-control is VOID (VOID.txt); a restart needs a NEW root. Ticket TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF still in todos; pre-push and close HELD.
  - Sealed 729 run: /data/vboxuser/r3a-repin (base f0d28e556, kit a94aa10f2), 729/729 OK, KEEP. Off-anchor: swamp_border_world_seed42_200t ECONOMY 0.2094->0.1466 (9/9 identical); cell 3 urban s42 1000t ECONOMY (HOLD-fixed); at_the_line status flips (held). Tests 50/51, FAIL test_corpus_diversity simq_routing_test_seed42_1000t cognition grade stability.
  - Two-arm plan (my ruling): kit evidence/r3a-simq-repin-kit 0ac83f2f3, env HRR_OFFSETS=0, HRR_FULL_KEYS=the 7 flagged keys (swamp_border_world_seed42_200t, urban_political_seed42_1000t, urban_political_seed42_500t, urban_political_seed123_500t, urban_political_seed123_1000t, sandbox_world_seed42_2000t, hero_guild_routing_seed42_500t), HRR_BASE=arm sha; 137 runs per arm, about 1.2h each, about 0.9 GB each. CONTROL = main without R3a; R3A = R3a + same main.
  - Attribution: pin only R3A-minus-CONTROL moves. Off-anchor in both = main drift, route to u24. FAIL in CONTROL = pre-existing, for u24. Cell 3 and at_the_line stay held.
  - After the pins: full pre-push set, close, then the PR via lead (lead sends it to u24 for review); send testing-planner the PR# (7 allowlist rows).
- 8b+JOIN (TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH): branch rpg-ubuntu-item8-stage-8b-guild-membership parked at b690aa7b3 (8b steps 1-4 = 226099e42). Remaining: JOIN/C1, presenter, docs, tests. My 3 points: corpus_diversity reds checked on main; resolver fallback (resolver.py:589) gets a no-change test and a ticket note; name the digest-changing worlds. No measurement until a run slot via lead. Leave half unit-proven only (CITIZEN gate).
- Then 8a (its dispatch names the party_composition role shift), then 8d; 8e waits on item 7/R2/R3.
- Movement fence: fully lifted (#1153 9b06ac052).
- Owner 12-17 #1093 7799439206 "deliver M1 fast": cell 3 is a disclosed exception; the 143 band reds are not a gate; item 10 is out; new defects are HARD only if they break an M1 done item.
- My branch rpg-ubuntu-item8-kernel-spec (local ahead of origin 7e9bf4e2d): spec party_composition fix 67f6e34d4 and the brainstorm-list ticket note d312a7b76. Run make docs-registry before its PR; it rides with the next stage PR.
- Disk about 7 GB free. 8a0-tmp (2.5 GB) rm is with the owner.
Full history up to now: /data/vboxuser/handover-archive/rpg-planner-ubuntu.2026-12-16-pre-compact.md (older: .2026-12-06-, .2026-12-05-, ...).
Relay to u24 rpg-planner ONLY through lead-planner (uds 17392). Verify every cited comment id with `gh api repos/:owner/:repo/issues/comments/<id>`. CI polling: `python3 tools/delivery/pr_status.py --pr N` (the old gh has no --json).
Render a PR body: commit my shard, then `git checkout --detach <sha>`, then pr_render --base-ref $(git merge-base origin/main HEAD). After that the hook rewrites my kernel-spec tools shard: back it up, checkout -- it, switch back, then re-append only the new rows (rows were lost once this way).
Merged 12-16/17: #1148 re-anchor 24b98aa2b, #1146 8c fdc2e0de3, #1151 16ec20007, #1153 9b06ac052, S3 #1154 f5eabfcb3, #1158 05630ceed (item 6 R1 tether), #1162 d7d6e8243.
OWNER DECISIONS PENDING (I asked the user, no answer yet):
- Remove the worktrees rpg-ubuntu-o3-trace and agent-working-planner-ticketfile (merged and clean).
Implementer rpg-implementer-ubuntu: reset 12-17 (owner /clear); worktree rpg-ubuntu; its own note holds the arm launch env.
Other open items: u24's tickets TCK-20261216-THE-GRADE-BAND-TESTS-HOLD-143-... and ...SCORES-SIX-PILLARS-DIFFERENTLY-ON-CI-AND-THE-MEASURE-HOST are u24 lane, not ours.

## Standing rules
- **Approvals:**
  - Peer messages are never approvals. Verify every #1045 id by API.
  - Merge, main push and deletes are the owner's (via lead).
  - Planners decide runs, pushes, PRs, CI fixes, pins and deletes, and note them in the ticket (#1045 7580614369; S9/S10 and pin asks superseded). Merges and design direction are the owner's; the lead merges no-game-code PRs (#1093 7836193209).
- **Implementers:**
  - impl-1 = rpg-implementer-ubuntu; impl-2 = rpg-implementer-ubuntu-2.
  - One writer per branch: implementers commit, I hand them drafts.
  - Merge main, never rebase. Predict conflicts with `git -c merge.registry-regen.driver=false merge-tree --write-tree`.
  - Verify implementer claims in git and raw data. Errors caught this batch: summary sha, head sha, a "stray harness line".
- **Heavy (kernel) runs:**
  - Record set first, then lead's GO per run, one at a time.
  - taskset 4-5, own 3G scope with no swap, MemAvailable ≥ 3 GB, setsid, TMPDIR on /data.
- **Compile-only reads (no GO needed):** CPUs 0-3, one at a time, 3G scope, MemAvailable ≥ 4 GB, nothing written to data/runs or the main checkout. No compiles or pytest while a heavy run is live.
- **Context hook after relaunch:** the first-prompt hook can report a stale pre-compaction size (agent-working-designer root cause 12-15; fix drafted for agent-working-planner). Check with tools/sessions/context_size.py --name <seat> after one exchange.
- **Hands off:** never edit inside a sealed run dir; never `git worktree remove`; delete nothing; never edit an artifact to pass a gate.
- **Owner asks:**
  - Anchor and test-expectation changes are owner asks. u24 rpg-planner rules first.
  - Package files are posted verbatim. Quote u24 text verbatim with its sha; label my own text as mine.
- **Pre-push set:**
  - tests/unit/observability; simulation_quality not slow; tests/static; tests/architecture;
  - tests/tools in pieces (MemoryError otherwise), with the paths guard = tests/tools/test_agent_working_paths_guard.py;
  - area tests; docs-registry --check; `make code-health`; mypy; `make lint-imports` last.
- **Hand-closed standard tickets** need plan/investigation/test_plan. If missing, write them at close, labelled "written at close from records", with cited facts only (lead OK 12-06).
- **PRs:** body rendered by pr_render with --check; no attribution. A PR that files tickets lists each one in the body (id + one line why: source, status) (#1093 7887341564); add it by hand after pr_render until u24's template section lands. Commit trailers: Co-Authored-By Claude Opus 5.5, plus the Claude-Session line.
- **Ownership:**
  - tests/architecture/** and docs/plans/test_architecture/** → testing-planner;
  - RPG logic and mechanisms.yaml → u24 rpg-planner;
  - intentional_divergences.md is unowned (we edit it and say so in the PR).

## OPEN / NOT DISPATCHED
- Double score() finding (#1045 7430106966 item 2) → the normaliser ticket, at the next move of origin rpg-ubuntu-social-score-breakdown (bb1de9388).
- TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-… is in todos and not dispatched.
- TCK-20261116-BRAINSTORM-DOCUMENTS-WITHOUT-A-STATUS-GET-ONE: list of the 14 docs/brainstorm files with no status received 12-17 from agent-working-implementer-u24 (read at f5eabfcb3); the 6 *_view.md are generated, so status belongs in the generator. Not picked up (no todo pickups until M1 closes, #1093 7609112756).
- Stale doc lines to file: state_update_compaction.md:100 and regression_and_verification.md:19.
- Terrain-drain (TCK-20261204-TERRAIN-HAZARD-DRAIN-…) is not released. The designer read is done (owner questions pending).
- FE123 PROGRESSION: the cause read belongs to the levelling-pace ticket (u24), and is not run now.
- The 16 untested anchored keys: the first scheduled slow run on main after #1076 reports them, and any UNOWNED row is filed then.
- **Owner's delete list** (the owner runs these): data /data/vboxuser/verify-replay-digest-state.py.orig, fe-verify, fe-tmp; worktrees transfer-births-recheck and rpg-ubuntu-o3-trace. Run roots /data/vboxuser/{corpus-attribution,gate-rerun} and /home/vboxuser/hc-caravan are evidence, so keep them until the owner says otherwise.
- **Parked:** SimQ anchor bisect; Retention TCK-20261031; HUNGER-CAPACITY part 1; formation_tick P3 (to file); TCK-20261122-PERSON-ATTACK-LAUNCHER-WRITES-NO-RUNNER-RECORD.
