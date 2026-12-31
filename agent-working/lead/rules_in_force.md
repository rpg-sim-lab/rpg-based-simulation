---
status: active
layer: ai
authority: P1
audience: agent
tags: [ai, process-improvement, governance]
---

# Owner rules in force

Every seat reads this page. rpg, testing and lead seats, and whoever changes game code, also read `rules_in_force_game.md`. Maintained by the lead seat: one row per standing owner rule, with the owner comment that made it. One-off ticket decisions are not listed. The comment holds the full wording and wins over the row; several rules from one comment share its row, lettered (a), (b). A replaced rule leaves the table and moves to the list at the end.

| id | rule | date | status |
|---|---|---|---|
| #715 6785100551 | A ceiling or budget raise must be infrequent and purposeful, and name a retiring ticket; repeated raises are flagged | 2026-11-11 | IN FORCE |
| #715 6911759453 | On contention, RPG gets the host slot, memory and owner time first; support lanes yield | 2026-11-16 | IN FORCE |
| #715 6997644382 | Tuning values (calendar, timers, rates, thresholds) live in data files, not in src constants | 2026-11-19 | IN FORCE |
| #715 7181423761 | Descriptive file names: no bare codes (K3, phase0, s9) in file names | 2026-11-26 | IN FORCE |
| #715 7186989213 | Land fixes with a works/doesn't signal and a revert path; balance never blocks (its "no /clear on size alone" clause is superseded by #1093 7665933516) | 2026-11-26 | IN FORCE |
| #715 7187036170 | Short one-item branches, merge main in often | 2026-11-26 | IN FORCE |
| #715 7189519258 | S11: lanes delete their own pytest basetemps under rpg-measure after the .out is written, logged | 2026-11-26 | IN FORCE |
| #715 7207747219 | One-off kits live on evidence/<scope>-kit branches cited by sha, never in main PRs | 2026-11-27 | IN FORCE |
| #715 7271438601 | If lane A cannot push a recorded push or PR, the lead does it with a plain push, logged | 2026-11-30 | IN FORCE |
| #715 7277753834 | No rpg/core engine optimisation now; performance findings are flags only | 2026-11-30 | IN FORCE |
| #1045 7412804725 | S12: seats clean their own session's data/runs by id via done_checker --clean-data-runs, id list filed first | 2026-12-04 | IN FORCE |
| #1045 7505730069 | Good enough and detectable: ~90% at 1x plus a fix beats 99% at 3-5x; never case-specific quick fixes | 2026-12-08 | IN FORCE |
| #1045 7555724547 | Kits use a fresh MYPY_CACHE_DIR in the out dir and assert mypy/pytest versions against uv.lock | 2026-12-09 | IN FORCE |
| #1045 7577378784 | S13: seats delete their own S9 run archive copies after a verified result, logged | 2026-12-10 | IN FORCE |
| #1045 7580614369 | Owner decides only merges and gameplay/design direction; planners decide runs, pushes, PRs, CI fixes, pins, deletes and note them in the ticket; owner log holds decisions, merges and rule changes only; no acks | 2026-12-10 | IN FORCE |
| #1093 7607385666 | Fresh-eyes review for src PRs | 2026-12-11 | IN FORCE |
| #1093 7665933516 | A seat over the threshold resets at its next non-critical stop and gets no new step or task first; more subagents and scripts | 2026-12-13 | IN FORCE |
| #1093 7666614212 | Seat notes follow one rules page and one handover template; out-of-date notes are flagged | 2026-12-13 | IN FORCE |
| #1093 7671021402 | After a start, /clear or compaction, a seat rereads its handover note and the rules page before its next step | 2026-12-13 | IN FORCE |
| #1093 7673971988 | A local-only commit whose branch and sha are in the seat's note does not block a reset; role cards stay at 456 tokens | 2026-12-13 | IN FORCE |
| #1093 7799831239 | The lead checks that each src PR's design was reviewed by its domain planner, and asks for the review when it was skipped. On u24 the lead checks only what 8177692824 names | 2026-12-17 | IN FORCE |
| #1093 7800006115 | Design review (vision fit, one-use-case coupling, future consumers) runs on plan.md before code when a plan adds a durable record or field, a shared mechanism or a cross-domain seam; summary to the lead; the owner confirms real architecture decisions | 2026-12-17 | IN FORCE |
| #1093 7800994277 | Design-review tiers: fitness tests; a blocking CI check that a triggered PR carries a design-fit reply (COUPLED blocks unless a gate-ledger override is recorded); LLM review on triggered plans only; lead design read | 2026-12-17 | IN FORCE |
| #1093 7801317277 | Reset-loss guard: the planner confirms its open items are in the seat's note before a /clear; after a reset the seat restates them to its planner | 2026-12-17 | IN FORCE |
| #1093 7804351652 | One reset threshold (250k) for all; an implementer resets at a ticket boundary when the next full cycle will not fit | 2026-12-17 | IN FORCE |
| #1093 7844544359 | The lead decides seat /clears after the note and counterpart checks, without a post on the owner log; the owner runs /clear | 2026-12-18 | IN FORCE |
| #1093 7836193209 | (b) New process tickets are frozen except speed-ups; idle ubuntu agent-working seats take an RPG lane; APPROVED_WITH_NOTES goes to code; at most 2 plan versions. (c) The lead may merge a PR with no src/, frontend/, data/, docs/mechanics, docs/engine, docs/parity_ledger or docs/world_rules change when merge_ready is READY, GitHub says MERGEABLE and a review is recorded; logged on the owner log. All other merges are the owner's. [(a), evidence by risk, is replaced by 8024911069] | 2026-12-18 | IN FORCE |
| #1093 7880739749 | (a) Who decides what is in the escalation table in cross_session_messages.md; a merge-gate exception needs an override record. (b) The host queue orders by written priority (host_queue.yaml), RPG first with aging; rpg-planner decides exceptions only. | 2026-12-20 | IN FORCE |
| #1093 7881373782 | (a) The lead keeps the merge gate, cross-domain coordination, exceptions and spot checks; no duplicated domain checks (on u24: who talks to the owner is in 8177211410, what the lead checks in 8177692824). (b) Direction: implementers become disposable workers, one bounded step and one durable run record each; planners decide the next work (rollout: 7983694718). (c) The shared brainstorm board is exploration only, never dispatch or approval. (d) Debugging time box: about two informative kits or one working day, without infra failures and queue waits; more needs new evidence or a new hypothesis. | 2026-12-20 | IN FORCE |
| #1093 7881864527 | Autonomy over coordination: no unnecessary cross-domain dependencies or micromanagement; the owner is asked only for judgment, direction or reserved authority | 2026-12-20 | IN FORCE |
| #1093 7884063169 | Up to about half of the process may be replaced or retired when it costs more than it protects, with a clear point, a reference and a rollback | 2026-12-20 | IN FORCE |
| #1093 7884291197 | Retiring a process mechanism: name its cost and its replacement, prove the replacement under normal and failure conditions, run both in parallel when practical, lose no information, keep a tested rollback | 2026-12-20 | IN FORCE |
| #1093 7887341564 | A PR that files tickets lists each one in its body: id, why it is filed, status | 2026-12-20 | IN FORCE |
| #1093 7879876328 | The lead may remove merged, clean worktrees to free disk | 2026-12-20 | IN FORCE |
| #1093 7899328498 | Docs: each rule has one home that others cite; durable prose names no file paths or line numbers; docs/brainstorm/mechanism_* views are generated, never committed; a closed plan gets status historical and a Landed line. All docs: new or changed text only, no bulk clean-up (8067514804) | 2026-12-21 | IN FORCE |
| #1093 7921008571 | u24 host runs go through the host queue. A planner approves only its own seats' plain non-measure jobs (60 min, 2G at most); rpg-planner approves the rest. Prune deletes only under the owner-approved policy | 2026-12-21 | IN FORCE |
| #1093 7921032607 | rpg-planner-ubuntu and rpg-planner (u24) message directly on PR review details (pins, overlaps, registry, evidence); leads keep slots, owner asks, merges, dispatch and rules | 2026-12-22 | IN FORCE |
| #1093 7933612626 | A refused or owner-only action: send your planner and host lead one line (action, refusal, exact sentence for the owner), then stop; never route around it. [Its per-push approval for feature branches: SUPERSEDED BY #1093 8055495132] | 2026-12-22 | IN FORCE |
| #1093 7978657505 | Background workers on u24 for agent-working-planner-u24 only: one at first, never more than 3, 90 min and 15 USD per run; small agent-working tickets only, and a refused command: 8135267411; it may remove a merged worker's own clean worktree | 2026-12-23 | IN FORCE |
| #1093 7982978801 | These seats run with the 283k auto-compact window instead of the 250k reset, each once it was relaunched with it: rpg-planner, rpg-designer, rpg-implementer (-2, -3), testing-planner, testing-implementer (-2), lead-planner-u24, the three u24 agent-working seats; on ubuntu rpg-planner-ubuntu, rpg-implementer-ubuntu (-2, -3), codebase-planner, codebase-implementer, agent-working-planner, platform-planner and lead-planner. They reread their handover note and the rules after each compaction and need no routine /clear; at 275k without a compaction the normal reset rule returns. Any other seat needs an owner ask | 2026-12-23 | IN FORCE |
| #1093 7983694718 | Workers replace implementer seats one domain at a time (agent-working, testing, RPG); each new domain and each retirement is an owner ask after a passed trial. For game and testing seats: 8096321376 | 2026-12-23 | IN FORCE |
| #1093 8004243369 | The lead may launch new seats | 2026-12-24 | IN FORCE |
| #1093 8024911069 | Until ~90% of the planned RPG exists: (a) before a behaviour PR merges: CI, one real-kernel scenario (default flags, control), one review; no full-world run. (b) Full-world runs once or twice a day on main only; a finding is a ticket (crash, nondeterminism, hard law, people eating people: P0) and merging continues unless main cannot run. (c) Deaths, extinctions, SimQ: listed daily, reviewed per milestone. (d) ~10 lines of results per PR; ledger and divergences per milestone. (e) Cognition ships without off switches. (f) Daily batch: more worlds, fewer seeds | 2026-12-24 | IN FORCE |
| #1093 8029776253 | Both hosts, the normal way since 8179293290: non-game work (nothing in src/, data/, config/) goes into about one or two PRs a day per planner, one commit per ticket; alone only if someone waits for it or it may need its own revert. Game code stays one behaviour per PR, except changes proven to alter nothing and tickets that edit the same lines | 2026-12-24 | IN FORCE |
| #1093 8052124461 | The ubuntu seats run in auto mode; merges stay the owner's (pushes: 8055495132) | 2026-12-25 | IN FORCE |
| #1093 8055495132 | Both hosts: a seat may push its own feature branch and open its PR without the owner once its planner has checked the exact sha (right content, related tests run, no secrets or private data: the repo is public); fix commits too; a planner checks its own. Still the owner's: merges (7836193209 (c) unchanged), pushes to main, deleting remote branches. Force pushes: 8055557865. A refused push stays refused: one line to the planner and host lead, then stop. No post on the owner log per push | 2026-12-25 | IN FORCE |
| #1093 8055557865 | Corrects 8055495132, both hosts: a seat may force-push its own feature branch without the owner, only with --force-with-lease and after its planner checked the new commit; never main, never another seat's branch. A review of the replaced commits no longer counts. If a seat's permission check refuses it, it stays refused | 2026-12-25 | IN FORCE |
| #1093 8056112941 | Models, both hosts (lead's reading), from each seat's next launch: implementer seats run Sonnet 5.6 or a newer Sonnet; planner, designer and lead seats Opus 5.6 or a newer Opus. A running seat is switched by the owner with /model | 2026-12-25 | IN FORCE |
| #1093 8096321376 | Workers replace the regular game and testing implementer seats on both hosts as one full switch (lead's reading): those seats take no new ticket, finish the one in hand, are merged and noted, then closed; new tickets go to workers. No end date; the other trial terms stay (8084210641, 8094049737): one worker at a time per planner (rpg-planner: 8154569084), 90 min and 15 USD per run, no push or merge, stop rules. Compared with earlier seat tickets, planner work counted in both. A closed seat may be started again if a ticket does not fit a worker, and the owner is told | 2026-12-26 | IN FORCE |
| #1093 8098623062 | rpg-planner, testing-planner and rpg-planner-ubuntu may each remove the worktree of their own background worker, only when its PR is merged and the tree is clean (`headless_cli end`, never forced); branches stay. Takes effect with the session_authority.yaml PR. Any other worktree or data removal stays the owner's, except the lead's in 7879876328 | 2026-12-27 | IN FORCE |
| #1093 8112450762 | Workers stay one fresh run per step on the same branch. Each worker ends with a short hand-on note (decided, tried and failed, left to do) for the next one, and planners cut a ticket into steps that each fit one run (built by agent-working-planner-u24) | 2026-12-27 | IN FORCE |
| #1093 8112658791 | When a ticket's plan needed the design-fit review, architecture-reviewer runs once more on the finished diff before the merge ask, started by the planner; one verdict line in the PR's Review notes. Other tickets skip it. The first read by a fresh reviewer on u24: 8248399543 | 2026-12-27 | IN FORCE |
| #1093 8118871088 | Calm pace, both hosts, until the owner ends it (ended for RPG work: 8154517475): written and running work is finished, no extra workers or parallel tickets to go faster, no pressure on merges. Not a stop: waiting work may be taken (8158236943) | 2026-12-27 | IN FORCE |
| #1093 8135267411 | On trial, both hosts: a worker whose refused command only reads or checks notes it in its report and goes on; it stops when the step cannot be finished without it. A refused command that could change, delete, push or send something, or an unclear one, stops the worker at once. Nothing refused is done another way | 2026-12-28 | IN FORCE |
| #1093 8143370813 | A daily report about the agents' work goes to a private repository every morning (8145844625). Questions for the owner are never put in a report; they are asked in a session and logged on the owner log | 2026-12-28 | IN FORCE |
| #1093 8158236943 | Quota is only recorded and holds back no work. Token saving has ended: every domain may take waiting work again, RPG first, without extra parallel work outside RPG (8118871088) | 2026-12-29 | IN FORCE |
| #1093 8158589888 | u24, until the owner says otherwise: RPG work, and the testing it needs, goes first for the queue, reviews and owner questions; agent-working goes on behind it | 2026-12-29 | IN FORCE |
| #1093 8174371020 | A u24 seat may delete files in its own scratch folder that it no longer needs: not another seat's files, not run data, nothing a record cites | 2026-12-29 | IN FORCE |
| #1093 8177211410 | u24: the owner talks to the domain seats directly. A designer asks about its domain's logic, a planner for its own merges, each in its own terminal: plain words, the point first, one question. The seat that hears a decision logs it on the owner log (rpg-private#2 8248514558) at once in the owner's words. After asking, it sends the lead only "waiting for owner", once. The lead keeps priorities, cross-domain questions, hosts and cost; the owner settles the agent-working process with agent-working-designer-u24 (8177633128) | 2026-12-29 | IN FORCE |
| #1093 8177633128 | Agent-working process: before a bigger choice, one page of outside research (3 to 5 sources, official docs and papers first), also for existing tools that could replace our own parts (8177738798). Copy what is well proven, try only what is still open; adopting a tool is the owner's choice. Small fixes skip it | 2026-12-29 | IN FORCE |
| #1093 8177692824 | u24, the lead's part of a delivery: before a merge ask a planner sends the lead the PR and the one point, but only when it loosens a check, touches another domain's files, adds a mechanism several domains will use or changes an earlier owner decision. The lead also watches conflicts and order, checks one merged PR a day, and traces what broke main | 2026-12-29 | IN FORCE |
| #1093 8177857682 | CLAUDE.md stays under 200 lines, and the owner rules are on two pages. A rule moved out of what every seat reads comes back when seats have missed it twice | 2026-12-29 | IN FORCE |
| #1093 8189113021 | u24: rpg-designer reads the daily world report, agent-working-designer-u24 the daily agent report, once a day. Each asks the owner only when he must decide; other findings go to the domain's planner as a ticket; nothing found means no message | 2026-12-29 | IN FORCE |
| rpg-private#2 8248514558 | Both hosts: the owner log is issue 2 of the private repository rpg-sim-lab/rpg-private; cite it as `rpg-private#2 <comment id>`. #1093 is closed and its citations stay valid. Public files, commits, PRs and issues give the citation and only what a reader needs: not the owner's words, no costs, no quota figures | 2026-12-31 | IN FORCE |

## Replaced rules

Old ids and the rule that holds now. The old wording is in the comment with that id.

- #715 6553765401, #715 6874643227, #715 6937264378, #715 6944269046, #1045 7370574131 -> #1045 7580614369
- #1093 7709730784, #1093 7946991212, #1093 7951759750, #1093 7952409049, #1093 7977457999, #1093 7974917959 -> #1093 8024911069
- #1093 7801867980 -> #1093 7844544359
- #1093 7935995145, #1093 8039934708 -> #1093 8055495132
- #1093 7944111649, #1093 8126228534, #1093 7999264225, #1093 8025884441, #1093 8053256420 -> #1093 7982978801
- #1093 8083682242 -> #1093 8158236943
- #1093 7978533475 -> #1093 8158589888
- #1093 7665975124 -> #1093 7804351652
