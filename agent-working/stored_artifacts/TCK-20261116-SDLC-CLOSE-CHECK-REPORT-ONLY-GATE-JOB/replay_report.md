---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB
artifact_type: investigation
tags: [ai, delivery, governance, testing]
---

# Close-check replay report (E1, AC3, AC6)

- Kit: evidence/close-check-replay-kit at 83bf219581d0fe541faa56f8e92ae61d48a8a2e3 (never merged to main); module under test: tools/gate_checks/post_close_check.py at gate 16dbf75b3 (sha256 e35aae9a2a55a2f4...).
- Start sha 183db2e9cc19e61a0fabcae2821554838c6b4445; the 50 newest closing commits from there (selection in the run-2 output dir).
- Run 1: kit b6fb87acd, S9 #1045 7416825528 + amend 7417023148, 2026-12-04 16:26-16:33Z. It exposed D1 and D2 (ticket Implementation Notes); its outputs are kept as *_run1.*.
- Run 2 (this report): kit 83bf21958, S9 #1045 7417680648, 2026-12-04 17:53:16-17:59:58Z; replay rc 0, 50/50.
- Run-2 outputs (off the repo, not committed): /mnt/data2/tmp-u24/gate_job_replay/replay_run2.out, replay_report_draft.md (machine draft), replay_lines.jsonl (sha256 de5c197dc22731854bad7eb3b9dafda570b29ea1251a054331f17ec80a12075b), selection.txt; judgement evidence judge_reverse_docs.out and judge_reverse_classes.out. Run 1's replay_lines_run1.jsonl: sha256 68c8b49dea53624686e52770e2a474050d8ac49b6df167e13456b1e2d926da17.
- Judged by agent-working-implementer-u24 (2026-12-05, from git show/ls-tree at each merge sha and at origin/main 19043cc2b; inspected, nothing run). Reviewed by agent-working-planner-u24: it read the summary and checked #1021 itself, not every row.
- Judged classes: real gap at merge; real gap, since fixed (with the fix cited); check false positive (with the documented shape named).


Closing commits replayed: 50

## Counts per condition and layer

| condition or layer | states |
|---|---|
| 5 changed docs are declared | flag: 17, pass: 33 |
| 7 src/ test directories ran | NA: 32, pass: 18 |
| 8 gate verdicts resolved | flag: 1, pass: 49 |
| OD-12 other open PR closes the same ticket | unknown: 50 |
| architecture verdict | missing: 25 |
| condition 1 finalized and frontmatter | flag: 6, pass: 58 |
| condition 2 artifacts migrated | NA: 23, flag: 1, pass: 40 |
| condition 3 working_log row | pass: 64 |
| condition 4 tier and priority | pass: 64 |
| condition 5 docs declared were updated | NA: 22, flag: 2, pass: 40 |
| condition 6 closure record | off until TCK-20261116-SDLC-CLOSURE-RECORD-AND-EVIDENCE-LAYERS: 64 |
| floor (CI lanes) | ran, passed: 48, skipped: 6 |
| floor (closer's run, self-reported) | no command recorded: 66, not named: 2, partial: 1 |
| lane agent-orchestration | ran, passed: 44, skipped: 6 |
| lane api-cli-engine | ran, passed: 44, skipped: 6 |
| lane arch-docs | ran, passed: 50 |
| lane code-health | ran, passed: 50 |
| lane code-health-sarif | continue-on-error, result not meaningful: 50 |
| lane docker-build | skipped: 50 |
| lane frontend | ran, passed: 2, skipped: 48 |
| lane integration | ran, passed: 44, skipped: 6 |
| lane migration-lanes | ran, passed: 17, skipped: 33 |
| lane perf-cert-arena | ran, passed: 23, skipped: 27 |
| lane scenario-lane | ran, passed: 15, skipped: 35 |
| lane simq-grade-drift | skipped: 50 |
| lane simulation-quality | ran, passed: 44, skipped: 6 |
| lane tools-a-e | ran, passed: 50 |
| lane tools-f-z | ran, passed: 50 |
| lane typecheck | ran, passed: 50 |
| lane unit-core-world | ran, passed: 44, skipped: 6 |
| lane unit-gameplay | ran, passed: 44, skipped: 6 |
| lane unit-infra | ran, passed: 44, skipped: 6 |
| layer 2 | ran, passed: 54, skipped: 3 |

## Closes with a flag or a missing pipeline-only check

| PR | ticket | flag or missing lines | floor | capped pytest | independent review | arch verdict | judged |
|---|---|---|---|---|---|---|---|
| #1057 | TCK-20261201-PLAN-AND-PARKED-EPIC-STATUS-MATCHES-WHAT-SHIPPED | PR: 5 changed docs are declared | - | lacked | lacked | - | check false positive: docs declared in folded form (dir prefix + bare names), see judge_reverse_classes.out |
| #1057 | TCK-20261204-CROSS-SESSION-GUIDE-NAMES-THE-FULL-APPROVALS-ISSUE | PR: 5 changed docs are declared | - | lacked | lacked | - | check false positive: docs declared in folded form (dir prefix + bare names), see judge_reverse_classes.out |
| #1057 | TCK-20261204-SESSION-STATUS-REAL-REPO-TEST-NEAR-ITS-TIMEOUT | PR: 5 changed docs are declared | - | lacked | lacked | - | check false positive: docs declared in folded form (dir prefix + bare names), see judge_reverse_classes.out |
| #1057 | TCK-20261204-SIMULATION-QUALITY-AND-EVENT-LEDGER-DOCS-HAVE-NO-OWNING-DOMAIN | PR: 5 changed docs are declared | - | lacked | lacked | - | check false positive: docs declared in folded form (dir prefix + bare names), see judge_reverse_classes.out |
| #1062 | TCK-20261204-THE-URBAN-POLITICAL-SEED42-SOCIAL-GRADE-RED-GETS-A-SCOPED-KNOWN-ENTRY |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1059 | TCK-20261204-A-MILESTONE-BASELINE-ACCEPTS-AN-OWNER-RULING-ON-THE-CURRENT-APPROVALS-ISSUE |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1061 | TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL | architecture verdict: TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL | lacked | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1058 | TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3 |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1060 | TCK-20261204-WEBSITE-LOCKFILE-PINS-WEBSOCKET-DRIVER-AND-WS-WITH-OPEN-SECURITY-ALERTS |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1056 | TCK-20261204-A-SLOW-LANE-RED-SHOWS-ITS-FAILING-VALUE-AND-A-SKIPPED-RUN-SAYS-IT-TESTED-NOTHING |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1054 | TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1052 | TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES | PR: 5 changed docs are declared; architecture verdict: TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1051 | TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA | architecture verdict: TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA | lacked | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1050 | TCK-20261201-FRONTEND-LOCKFILE-PINS-CROSS-SPAWN-WITH-AN-OPEN-CRITICAL-ALERT |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1049 | TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA | ticket TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA: 1 finalized and frontmatter; architecture verdict: TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA | - | lacked | lacked | lacked | real gap at merge: stored-artifact frontmatter invalid; follow-up ticket filed (per agent-working-planner-u24); not on origin/main 19043cc2b yet |
| #1048 | TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT | PR: 5 changed docs are declared; architecture verdict: TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1046 | TCK-20261007-EAT-BESIDE-THE-INN-FEEDS-A-SUBJECT-THAT-CANNOT-PAY-FREE-MEAL | ticket TCK-20261007-EAT-BESIDE-THE-INN-FEEDS-A-SUBJECT-THAT-CANNOT-PAY-FREE-MEAL: 1 finalized and frontmatter | - | lacked | lacked | - | real gap at merge: stored-artifact frontmatter invalid; follow-up ticket filed (per agent-working-planner-u24); not on origin/main 19043cc2b yet |
| #1046 | TCK-20261109-M1-HONEST-PERCEPTION-DEFAULTS |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1044 | TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE | ticket TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE: 1 finalized and frontmatter; architecture verdict: TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUN… | - | lacked | lacked | lacked | real gap at merge: stored-artifact frontmatter invalid; follow-up ticket filed (per agent-working-planner-u24); not on origin/main 19043cc2b yet |
| #1043 | TCK-20261201-WEBSITE-LOCKFILE-PINS-CROSS-SPAWN-AND-WEBPACK-DEV-MIDDLEWARE-WITH-OPEN-ALERTS |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1042 | TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN | architecture verdict: TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN | lacked | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1037 | TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP | PR: 5 changed docs are declared; architecture verdict: TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1036 | TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE | architecture verdict: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE | - | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1036 | TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS | architecture verdict: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS | - | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1036 | TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION | architecture verdict: TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION | - | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1035 | TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP | PR: 5 changed docs are declared; architecture verdict: TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP | lacked | lacked | lacked | lacked | check false positive: generated view regenerated (mechanism_verification_view.md) |
| #1034 | TCK-20261130-PR-BODY-SHOWS-ONE-TEST-SUMMARY-LINE-WITH-NO-SIGN-OF-MORE |  | lacked | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1033 | TCK-20261130-PR-BODY-DROPS-KNOWN-GAPS-PAST-THE-VERIFICATION-CAP |  | lacked | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1032 | TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON | PR: 5 changed docs are declared; architecture verdict: TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON | lacked | lacked | lacked | lacked | check false positive: generated view regenerated (mechanism_verification_view.md) |
| #1031 | TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS | PR: 5 changed docs are declared; architecture verdict: TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS | - | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1030 | TCK-20261103-TWO-UNOWNED-V3-STARVATIONS-APPEARED-ON-MAIN-WITH-THE-RETREAT-FIX |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1030 | TCK-20261122-THREE-STARVING-BODIES-DIE-WITH-WAYS-UNTRIED-ONCE-THE-TOWN-HEAL-STOPS-HIDING-THEM |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1030 | TCK-20261129-A-CROWDED-FRONTIER-GOBLIN-STARVES-WITH-FORAGE-INN-MEAL-AND-SCAVENGE-UNTRIED |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1029 | TCK-20261129-PERF-SWAP-OUT-LABELS-RECORDED-AS-ZERO-ARE-WRONG-OR-NOT-ESTABLISHED |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1028 | TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE |  | lacked | lacked | - | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1024 | TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION | PR: 5 changed docs are declared; architecture verdict: TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1027 | TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN | PR: 5 changed docs are declared; architecture verdict: TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN | - | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1026 | TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE | PR: 5 changed docs are declared; architecture verdict: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1025 | TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK | architecture verdict: TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK | - | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1023 | TCK-20261129-SLOW-KNOWN-REDS-RETIRE-THE-THREE-EXPIRED-POPULATION-STABILITY-ENTRIES |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1022 | TCK-20261124-STEAL-REPORT-NEGATIVE-DELTAS-AND-THE-FAILED-RUN-COUNTERS | PR: 5 changed docs are declared | lacked | lacked | lacked | - | check false positive: ride-along doc named by another ticket file in the PR |
| #1021 | TCK-20261123-RETIRE-THE-HELD-ROW-ENTRIES-THAT-OWN-ONLY-SKIPPED-ANCHOR-BAND-TESTS | PR: 8 gate verdicts resolved | - | lacked | lacked | - | real gap at merge; outcome recorded on testing-artifact-type-hygiene 348ce04e2, not on main yet (gv-b16ed3f06ce04aa1, gate cli:done_checker_static, fixed_and_rerun, follow-up gv-5d2b1216006f476e). gv-d0d0de917e494c0a (gate Finalize:...run_finalize_selfcheck) is resolved by the ledger's own derived rule: gv-5d2b1216006f476e is a later PASS on the same ticket and gate_id, so derive_outcomes gives fixed_and_rerun; gv-b16ed3f06ce04aa1 has a different gate_id, so no PASS derives for it |
| #1021 | TCK-20261129-SLOW-KNOWN-REDS-TWO-1129-ENTRIES-REDATED-TO-1213 | PR: 8 gate verdicts resolved | - | lacked | lacked | - | real gap at merge; outcome recorded on testing-artifact-type-hygiene 348ce04e2, not on main yet (gv-b16ed3f06ce04aa1, gate cli:done_checker_static, fixed_and_rerun, follow-up gv-5d2b1216006f476e). gv-d0d0de917e494c0a (gate Finalize:...run_finalize_selfcheck) is resolved by the ledger's own derived rule: gv-5d2b1216006f476e is a later PASS on the same ticket and gate_id, so derive_outcomes gives fixed_and_rerun; gv-b16ed3f06ce04aa1 has a different gate_id, so no PASS derives for it |
| #1020 | TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT | PR: 5 changed docs are declared; architecture verdict: TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1019 | TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND | PR: 5 changed docs are declared; architecture verdict: TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1018 | TCK-20261031-DEATH-CLOSES-NO-PROJECT | architecture verdict: TCK-20261031-DEATH-CLOSES-NO-PROJECT | lacked | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1016 | TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH | PR: 5 changed docs are declared; architecture verdict: TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH | lacked | lacked | lacked | lacked | check false positive: ride-along doc named by another ticket file in the PR |
| #1016 | TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK | PR: 5 changed docs are declared; architecture verdict: TCK-20261030-STALEMATE-BREAK-OVERWRITES-A-PROJECT-MOVE-EVERY-TICK | lacked | lacked | lacked | lacked | check false positive: ride-along doc named by another ticket file in the PR |
| #1016 | TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD | PR: 5 changed docs are declared; architecture verdict: TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD | lacked | lacked | lacked | lacked | check false positive: ride-along doc named by another ticket file in the PR |
| #1015 | TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER | PR: 5 changed docs are declared; architecture verdict: TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER | lacked | lacked | lacked | lacked | check false positive: folded declarations + one generated view (content_usage_matrix.md) |
| #995 | TCK-20261023-FREE-MEAL-REMOVED-AS-ITS-OWN-STEP-BEFORE-M1 | PR: 5 changed docs are declared; architecture verdict: TCK-20261023-FREE-MEAL-REMOVED-AS-ITS-OWN-STEP-BEFORE-M1 | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #996 | TCK-20261117-A-SUBJECT-RE-CHOOSES-THE-TARGET-IT-JUST-GAVE-UP-ON | PR: 5 changed docs are declared; architecture verdict: TCK-20261117-A-SUBJECT-RE-CHOOSES-THE-TARGET-IT-JUST-GAVE-UP-ON | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #996 | TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON | PR: 5 changed docs are declared; architecture verdict: TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON | lacked | lacked | lacked | lacked | real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #996 | TCK-20261124-NAVIGATION-STATE-MOVES-OUT-OF-STATE-PY | ticket TCK-20261124-NAVIGATION-STATE-MOVES-OUT-OF-STATE-PY: 2 artifacts migrated; ticket TCK-20261124-NAVIGATION-STATE-MOVES-OUT-OF-STATE-PY: 5 docs declared were updated; PR: 5 changed docs are declared; architecture verdict: TCK-20261124… | lacked | lacked | lacked | lacked | real gap at merge: standard-tier ticket closed with no staging artifacts (ticket says 'none (a pure move)'); none exist on main; condition 5 forward's unreadable investigation.md is the same gap; real gap at merge (declaration only): docs updated in the PR but not listed by any closing ticket; see judge_reverse_classes.out |
| #1014 | TCK-20261124-A-WALL-CLOCK-TIMER-IN-THE-REPLAY-STREAM-MAKES-REPLAY-FILES-NON-REPRODUCIBLE | architecture verdict: TCK-20261124-A-WALL-CLOCK-TIMER-IN-THE-REPLAY-STREAM-MAKES-REPLAY-FILES-NON-REPRODUCIBLE | lacked | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1013 | TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK | architecture verdict: TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK | lacked | lacked | lacked | lacked | not judged: no flag line (arch missing or pipeline-only only) |
| #1012 | TCK-20261124-STATE-DIGEST-PROBE-SKIPS-A-SYNTHESIZED-RECORD-WHOSE-ID-WAS-REUSED | ticket TCK-20261124-STATE-DIGEST-PROBE-SKIPS-A-SYNTHESIZED-RECORD-WHOSE-ID-WAS-REUSED: 1 finalized and frontmatter | - | lacked | lacked | - | real gap at merge: stored-artifact frontmatter invalid; follow-up ticket filed (per agent-working-planner-u24); not on origin/main 19043cc2b yet |
| #1011 | TCK-20261119-FRONTEND-MAJORS-FROM-THE-CLOSED-DEPENDABOT-811-MOVE-ONE-AT-A-TIME |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1010 | TCK-20261118-CPU-STEAL-AND-SWAP-COUNTERS-IN-EVERY-TIMING-RECORD |  | lacked | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1010 | TCK-20261119-RERUN-OF-R1-R4-AND-MIXED-400-PYSPY-ON-CPUS-4-5 |  | lacked | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |
| #1009 | TCK-20261123-STATE-DIGEST-PROBE-SET-PERTURBATION-MUST-CHANGE-THE-SET | ticket TCK-20261123-STATE-DIGEST-PROBE-SET-PERTURBATION-MUST-CHANGE-THE-SET: 1 finalized and frontmatter | - | lacked | lacked | - | real gap at merge: stored-artifact frontmatter invalid; follow-up ticket filed (per agent-working-planner-u24); not on origin/main 19043cc2b yet |
| #1008 | TCK-20261123-SIMQ-REANCHOR-ONLY-KEY-MODE-FOR-A-PARTIAL-RE-ANCHOR | ticket TCK-20261123-SIMQ-REANCHOR-ONLY-KEY-MODE-FOR-A-PARTIAL-RE-ANCHOR: 1 finalized and frontmatter | - | lacked | lacked | - | real gap at merge: stored-artifact frontmatter invalid; follow-up ticket filed (per agent-working-planner-u24); not on origin/main 19043cc2b yet |
| #1001 | TCK-20261119-PROJECT-SYNC-READS-REMOTE-BRANCHES-NOT-ONLY-CHECKED-OUT-WORKTREES | ticket TCK-20261119-PROJECT-SYNC-READS-REMOTE-BRANCHES-NOT-ONLY-CHECKED-OUT-WORKTREES: 5 docs declared were updated | - | lacked | lacked | - | check false positive: a Disposition closure (STALE-PREMISE, owner #715 2026-11-20, no src) needs no artifacts; condition 2 correctly gives NA (disposition), but condition 5 forward (_docs_forward) does not check the disposition and reads the absent investigation.md - a check gap, listed in Follow-up |
| #1000 | TCK-20261123-FOUR-CORPUS-GRADE-STABILITY-GUARDS-PASS-AND-FAIL-ON-THE-SAME-SHA-GET-FLAKY-ENTRIES |  | - | lacked | lacked | - | not judged: no flag line (arch missing or pipeline-only only) |

## Measured noise (the check ships as it is: owner "signal over perfect fix", #715 7186989213)

- Condition 5 reverse: 17 PRs flagged, 87 docs. 7 of the 17 PR flags and about 47 of the 87 docs are false positives of a named shape: 25 docs declared in folded form (a directory prefix plus bare names), 16 generated views, 6 named by a ride-along ticket file in the same PR. The other 10 PRs are real declaration gaps (docs updated but not listed; 12 are parity_ledger yaml files).
- Condition 5 forward: #1001 is a false positive (Disposition closure; see below). #996's is the same gap as its condition 2 flag.
- Lane layer: 0 flags across 50 PRs after D1 and D2.

## Follow-up (planner files the ticket; not in this PR)

1. Condition 5 reverse accepts: (a) the outputs of the registry/view generators, taken from the generators rather than a hand list; (b) a doc named by any other ticket file changed in the same PR; (c) the strict folded form, only on Files Changed / Related Docs lines. The bare-name count above used a looser match over the whole ticket body, so (c) may clear somewhat fewer. No parity-ledger rule: naming the file is cheap.
2. Condition 5 forward gives NA for a valid Disposition closure, as condition 2 does (#1001: `_docs_forward` reads investigation.md without checking `_disposition`).
