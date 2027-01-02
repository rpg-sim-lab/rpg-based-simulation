# SEQUENCE: seat-communication (epic TCK-20261219-SEAT-COMMUNICATION-EPIC)

Owner approval #1093 7865194672, plan 19902700f.

Amended by owner #1093 7879876328 (2026-12-20): go-live waits on no RPG work; each piece goes live when it is built, reviewed and merged; the cut is per piece.

1. TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS: baseline step first (no code, DONE 892c9a07f), then the columns.
2. In parallel, now: TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE step 0 spike (stop and report to the lead either way); TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT (C3); TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS (C2; its run-record views are built against fixtures until C1 writes run records).
3. After the spike: HEADLESS-IMPLEMENTER-LIFECYCLE build. Then TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS (split 2026-12-22: --end, SessionStart line, pruning).
4. After the port: TCK-20261219-SEAT-COMMS-HOST-QUEUE-GATE-V5-LIGHT, TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD.
5. Go-live per piece (TCK-20261219-SEAT-COMMS-GO-LIVE): C3 host lock at an empty queue once merged; C2 status lines once merged; C1 headless implementers once merged. Each piece's owner diffs (CLAUDE.md, settings, authority) go to the lead bundled before that piece goes live. Each go-live date is recorded.
6. TCK-20261219-SEAT-COMMS-AFTER-REPORT: six days after each piece's go-live, compared per piece.

D3 (auto-delete head branches) is a repository setting, not a ticket: the lead or owner turns it on.

## Re-scope 2026-12-20 (owner #1093 7884003786): process optimization lanes
- Lane A (critical, agent-working-implementer-u24): C3 rerun q133 -> C3 PR (H6 mapping, withdraw, logged --before) -> C2 build (+ queue-job transitions, heartbeat) -> C1 build (disposable workers, 7881373782) -> C5 per-piece bundles.
- Lane B (now, parallel, implementer subagents in own worktrees, disjoint files): TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE, TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY, TCK-20261220-CONTEXT-STARTUP-INVENTORY, then C4 steps 2-5 (+ counters).
- Owner items (bundled by the lead): TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK, TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT policy, C1 deny rules, C5 wording, then TCK-20261220-CONTEXT-LAYERING-CLAUDE-MD after the inventory numbers.
- Last: TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT; after-report.
- W7 (owner #1093 7884215864, lane B, off the critical path): TCK-20261220-OWNER-INDEX-GENERATED-READ-MODEL; label + issue convention are an owner bundle item.
- Retire lane (owner #1093 7884291197): TCK-20261220-CLOSE-TICKET-ONE-COMMAND, -ARTIFACTS-ONE-LOCATION, -WORKING-LOG-DERIVED, -MONITORING-ROWS-OUT-OF-GIT (B1 landed #1217), TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD (after 7 days of parallel run), then -CLAUDE-MD-RETIRE-WORDING (one owner diff).

## Doc fan-out retire rows (owner #1093 7899328498, 2026-12-21)
Order: R15 TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED (+ priority-view test fix) -> R16 TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE (+ compliance/checklist.md historical, CLAUDE.md line) -> R14 TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE (line numbers first; non-RPG docs + rule wording; RPG docs forward-only) -> R13 TCK-20261221-ONE-HOME-PER-RULE. Report-only, no new blocking gate. Each lands -> rules_in_force row text to lead-planner-u24. DOC-CITATION re-scope after R14's first folder.
- Owner #1093 7946991212 C-E, scoped 2026-12-22, decided #1093 7951759750 (C taken by testing-planner's lane, ticket file on testing-planner-parking 954287b63, not here; D default rule; E investigate by rpg): TCK-20261222-THE-BEHAVIOUR-KIT-REPORT-LISTS-DEATHS-BY-KILLER-FROM-THE-CAUSE-RECORD (C), TCK-20261222-A-STEP-THAT-CHANGES-NO-BEHAVIOUR-LANDS-AS-ITS-OWN-PR (D), TCK-20261222-KERNEL-RUNS-FIXTURE-IS-RE-RECORDED-BY-BEHAVIOUR-PRS-THAT-DO-NOT-TOUCH-THE-EXTRACTOR (E).
- Filed 2026-12-23, after the epic's main pieces: TCK-20261223-SEAT-NOTE-CHECK-RUNS-AGAIN-AT-THE-COMPACTION (owner #1093 7982978801 item 2), TCK-20261223-HOST-QUEUE-ASKS-NO-RUNNER-READS-AND-TWO-REFUSED-SHELL-FORMS, TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS (split from RUN-END).
- Filed 2026-12-24, after the store flip is merged: TCK-20261224-FOUR-TEST-GUARDS-CANNOT-SEE-A-STRAY-WRITE-INTO-THE-MONITORING-STORE (P3).
- Moved to the todo folder 2026-12-24, no longer part of the epic: R13, R14, W7, JOB-ENV-CWD, OVERLAP and CONTEXT-LAYERING; R12 filed there as TCK-20261224-SEARCH-FIRST-RULE-EXEMPTS-A-KNOWN-FILE.
