---
status: active
layer: ai
authority: P1
audience: agent
tags: [ai, process-improvement, governance]
---

# Owner rules in force

Maintained only by the lead seat. One row per standing owner rule, with the owner comment that made it. A replaced rule stays as a row marked `SUPERSEDED BY` the newer row. One-off ticket decisions are not listed; read them on their issue. Rows are short: the owner comment holds the full wording and wins over the row. Several rules from one comment share its row, lettered (a), (b).

| id | rule | date | status |
|---|---|---|---|
| #715 6553765401 | S5: a seat may take the lead's recommended option on a routine ask, logged first | 2026-11-01 | SUPERSEDED BY #1045 7580614369 |
| #715 6785100551 | A ceiling or budget raise must be infrequent and purposeful, and name a retiring ticket; repeated raises are flagged | 2026-11-11 | IN FORCE |
| #715 6874643227 | Every delete, even a probe the seat made, needs the owner's yes via the lead | 2026-11-14 | SUPERSEDED BY #1045 7580614369 |
| #715 6911759453 | On contention, RPG gets the host slot, memory and owner time first; support lanes yield | 2026-11-16 | IN FORCE |
| #715 6937264378 | S9: frozen-tree M1 runs with verified hashes are recorded by the lead on the log first | 2026-11-17 | SUPERSEDED BY #1045 7580614369 |
| #715 6944269046 | S10: feature-branch pushes are verified and recorded by the lead first | 2026-11-17 | SUPERSEDED BY #1045 7580614369 |
| #715 6966949325 | Fantasy kinds have their own origins (undead from corpses, magic); no "every kind" rule from natural species only | 2026-11-18 | IN FORCE |
| #715 7074277591 | Checks never split victims into person and non-person; kinds are equal, only properties differ | 2026-11-22 | IN FORCE |
| #715 7074514233 | Combat has many motives: group combat measures by motive, not diet; uneaten kills are not bad by default | 2026-11-22 | IN FORCE |
| #715 7131896269 | Fantasy RPG core first (levelling, combat, strategy); economy and politics only work-enough | 2026-11-24 | IN FORCE |
| #715 7181423761 | Descriptive file names: no bare codes (K3, phase0, s9) in file names | 2026-11-26 | IN FORCE |
| #715 7186989213 | Land fixes with a works/doesn't signal and a revert path; balance never blocks (its "no /clear on size alone" clause is superseded by #1093 7665933516) | 2026-11-26 | IN FORCE |
| #715 7187036170 | Short one-item branches, merge main in often; cognition plan after M1 | 2026-11-26 | IN FORCE |
| #715 7189519258 | S11: lanes delete their own pytest basetemps under rpg-measure after the .out is written, logged | 2026-11-26 | IN FORCE |
| #715 7207747219 | One-off kits live on evidence/<scope>-kit branches cited by sha, never in main PRs | 2026-11-27 | IN FORCE |
| #715 7271438601 | If lane A cannot push a recorded push or PR, the lead does it with a plain push, logged | 2026-11-30 | IN FORCE |
| #715 7277753834 | No rpg/core engine optimisation now; performance findings are flags only | 2026-11-30 | IN FORCE |
| #1045 7370574131 | Test pin number changes are owner asks via the lead | 2026-12-03 | SUPERSEDED BY #1045 7580614369 |
| #1045 7412804725 | S12: seats clean their own session's data/runs by id via done_checker --clean-data-runs, id list filed first | 2026-12-04 | IN FORCE |
| #1045 7505730069 | Good enough and detectable: ~90% at 1x plus a fix beats 99% at 3-5x; never case-specific quick fixes | 2026-12-08 | IN FORCE |
| #1045 7548260204 | Every action comes from the brain: no fixed reflex lists that bypass it; rework in the cognition milestone | 2026-12-09 | IN FORCE |
| #1045 7555724547 | Kits use a fresh MYPY_CACHE_DIR in the out dir and assert mypy/pytest versions against uv.lock | 2026-12-09 | IN FORCE |
| #1045 7572628217 | Realism is a shortcut, not a goal: judge designs by fun, diversity, unpredictability, richness | 2026-12-10 | IN FORCE |
| #1045 7572551320 | A reflex is a fast path inside the entity's thinking component (same per-kind data and trace), not a separate system | 2026-12-10 | IN FORCE |
| #715 6997644382 | Tuning values (calendar, timers, rates, thresholds) live in data files, not in src constants | 2026-11-19 | IN FORCE |
| #1045 7577378784 | S13: seats delete their own S9 run archive copies after a verified result, logged | 2026-12-10 | IN FORCE |
| #1045 7580614369 | Owner decides only merges and gameplay/design direction; planners decide runs, pushes, PRs, CI fixes, pins, deletes and note them in the ticket; owner log holds decisions, merges and rule changes only; no acks | 2026-12-10 | IN FORCE |
| #1093 7607385666 | Fresh-eyes review for src PRs | 2026-12-11 | IN FORCE |
| #1093 7608097334 | SimQ is maintained as integration and end-to-end testing | 2026-12-11 | IN FORCE |
| #1093 7608108357 | SimQ checks scores and event data | 2026-12-11 | IN FORCE |
| #1093 7609112756 | No todo pickups until M1 closes. Exceptions: route epic 7647520657, town defence (P2) 7836525274, one code-only M1 item on ubuntu 7921032607, the SimQ anchor-tolerance ticket 7946991212, frontend lint and three parity rows 8020009663, non-RPG todos 8015742335 | 2026-12-11 | SUPERSEDED BY #1093 8024823309 |
| #1093 7836525274 | The full RPG is observer-only. Town defence step A runs beside the M1 close; its fight-back and flight hold are the first slice of the scored-brain rework (8025134361). P0 may start (8024823309) | 2026-12-18 | IN FORCE |
| #1093 7651336050 | Action selection weighs needs and goals; no detailed per-case conditions in the entity | 2026-12-12 | IN FORCE |
| #1093 7651419538 | No narrow exceptions to world rules: never bend a foundation rule (e.g. night sight) for one case; only natural traits differ | 2026-12-12 | IN FORCE |
| #1093 7651559173 | Day/night is factor-based scoring, not if(day)/else(night) branches | 2026-12-12 | IN FORCE |
| #1093 7665933516 | A seat over the threshold resets at its next non-critical stop and gets no new step or task first; more subagents and scripts | 2026-12-13 | IN FORCE |
| #1093 7665975124 | The reset threshold is 250k context | 2026-12-13 | IN FORCE |
| #1093 7666614212 | Seat notes follow one rules page and one handover template; out-of-date notes are flagged | 2026-12-13 | IN FORCE |
| #1093 7671021402 | After a start, /clear or compaction, a seat rereads its handover note and the rules page before its next step | 2026-12-13 | IN FORCE |
| #1093 7673971988 | A local-only commit whose branch and sha are in the seat's note does not block a reset; role cards stay at 456 tokens | 2026-12-13 | IN FORCE |
| #1093 7709730784 | A behaviour PR's test kit runs the @slow tests in every test domain it touches (at least tests/mechanic_scenarios for sim behaviour) and lists them in the PR body | 2026-12-15 | SUPERSEDED BY #1093 8024911069 |
| #1093 7799831239 | The lead checks that each src PR's design was reviewed by its domain planner, and asks for the review when it was skipped | 2026-12-17 | IN FORCE |
| #1093 7800006115 | Design review (vision fit, one-use-case coupling, future consumers) runs on plan.md before code when a plan adds a durable record or field, a shared mechanism or a cross-domain seam; summary to the lead; the owner confirms real architecture decisions | 2026-12-17 | IN FORCE |
| #1093 7800994277 | Design-review tiers: fitness tests; a blocking CI check that a triggered PR carries a design-fit reply (COUPLED blocks unless a gate-ledger override is recorded); LLM review on triggered plans only; lead design read | 2026-12-17 | IN FORCE |
| #1093 7801317277 | Reset-loss guard: the planner confirms its open items are in the seat's note before a /clear; after a reset the seat restates them to its planner | 2026-12-17 | IN FORCE |
| #1093 7801867980 | The lead decides seat /clears after the note check and the counterpart check, and logs each; the owner only runs /clear | 2026-12-17 | SUPERSEDED BY #1093 7844544359 |
| #1093 7844544359 | The lead decides seat /clears after the note and counterpart checks, without a #1093 post; the owner runs /clear | 2026-12-18 | IN FORCE |
| #1093 7804351652 | One reset threshold (250k) for all; an implementer resets at a ticket boundary when the next full cycle will not fit | 2026-12-17 | IN FORCE |
| #1093 7836193209 | (a) [SUPERSEDED BY #1093 8024911069] Evidence by risk: SMALL = CI, review, revert path; BEHAVIOUR = one standard kit run per PR; DESIGN = plan-stage review and kit. SimQ runs nightly on main. (b) New process tickets are frozen except speed-ups; idle ubuntu agent-working seats take an RPG lane; APPROVED_WITH_NOTES goes to code; at most 2 plan versions. (c) The lead may merge a PR with no src/, frontend/, data/, docs/mechanics, docs/engine, docs/parity_ledger or docs/world_rules change when merge_ready is READY, GitHub says MERGEABLE and a review is recorded; logged on #1093. All other merges are the owner's. | 2026-12-18 | IN FORCE |
| #1093 7880739749 | (a) Who decides what is in the escalation table in cross_session_messages.md; a merge-gate exception needs an override record. (b) The host queue orders by written priority (host_queue.yaml), RPG first with aging; rpg-planner decides exceptions only. | 2026-12-20 | IN FORCE |
| #1093 7881373782 | (a) The lead keeps owner communication, the merge gate, cross-domain coordination, exceptions and spot checks; no duplicated domain checks. (b) Direction: implementers become disposable workers, one bounded step and one durable run record each; planners decide the next work (rollout: 7983694718). (c) The shared brainstorm board is exploration only, never dispatch or approval. (d) Debugging time box: about two informative kits or one working day, without infra failures and queue waits; more needs new evidence or a new hypothesis. | 2026-12-20 | IN FORCE |
| #1093 7881864527 | Autonomy over coordination: no unnecessary cross-domain dependencies or micromanagement; the owner is asked only for judgment, direction or reserved authority | 2026-12-20 | IN FORCE |
| #1093 7883066824 | Survival-rate balance gets little effort now: a shift or extinction from food scarcity or ecosystem balance is disclosed in the PR body, with no kits, tuning or owner ask. People-on-people predation and defect-caused deaths still stop. Light rebalancing of bodies that die far too fast: 8016021588 | 2026-12-20 | IN FORCE |
| #1093 7884063169 | Up to about half of the process may be replaced or retired when it costs more than it protects, with a clear point, a reference and a rollback | 2026-12-20 | IN FORCE |
| #1093 7884291197 | Retiring a process mechanism: name its cost and its replacement, prove the replacement under normal and failure conditions, run both in parallel when practical, lose no information, keep a tested rollback | 2026-12-20 | IN FORCE |
| #1093 7887341564 | A PR that files tickets lists each one in its body: id, why it is filed, status | 2026-12-20 | IN FORCE |
| #1093 7899328498 | Docs: each rule has one home that others cite; durable prose names no file paths or line numbers; docs/brainstorm/mechanism_* views are generated, never committed; a closed plan gets status historical and a Landed line. RPG docs: new or changed text only | 2026-12-21 | IN FORCE |
| #1093 7921008571 | u24 host runs go through the host queue. A planner approves only its own seats' plain non-measure jobs (60 min, 2G at most); rpg-planner approves the rest. Prune deletes only under the owner-approved policy | 2026-12-21 | IN FORCE |
| #1093 7921032607 | rpg-planner-ubuntu and rpg-planner (u24) message directly on PR review details (pins, overlaps, registry, evidence); leads keep slots, owner asks, merges, dispatch and rules | 2026-12-22 | IN FORCE |
| #1093 7933612626 | A refused or owner-only action: send your planner and host lead one line (action, refusal, exact sentence for the owner), then stop; never route around it. Feature-branch pushes keep per-push approval | 2026-12-22 | IN FORCE |
| #1093 7935995145 | Ubuntu, until 2026-12-29: one asker per owner-approved push (the seat that runs it); a seat approved in another window tells the others at once and after the push | 2026-12-22 | IN FORCE |
| #1093 7944111649 | Compaction pilot, testing-planner and testing-implementer only (exception to 7665933516): auto-compact window 283k; at 250k they finish the current ticket or step and start no new ticket; at 275k without a compaction the normal reset rule returns; report after 5 working days or 10 compactions | 2026-12-22 | SUPERSEDED BY #1093 7982978801 |
| #1093 7946991212 | Landing window, both hosts: once a behaviour PR's (src/, data/, config/) final kit starts, no other behaviour PR is offered for merge until it merges or drops out; the leads agree what reruns if main moves | 2026-12-22 | SUPERSEDED BY #1093 8024911069 |
| #1093 7951759750 | A step that changes no behaviour lands as its own PR, proven by equal state hashes; otherwise the PR body gives the reason | 2026-12-22 | SUPERSEDED BY #1093 8024911069 |
| #1093 7952409049 | Shared long-run trial, both hosts, 2026-12-23 01:30Z to 2026-12-30 01:30Z (rules: 7974917959): one nightly batch checks most behaviour PRs together; the landing window covers risk-list PRs only and the per-PR kit is suspended for the others | 2026-12-22 | SUPERSEDED BY #1093 8024911069 |
| #1093 7977457999 | Same trial: a risk-list PR may use one nightly-batch.yml run on its head (3 worlds, 7,200 ticks, seeds 42-49) instead of its own runs on 42 and 123, if src, data and config equal the final head; reference is the PR's own base; an alarm goes to 8 fresh seeds before a merge ask | 2026-12-23 | SUPERSEDED BY #1093 8024911069 |
| #1093 7978533475 | Until the epic closes: TCK-20261219-SEAT-COMMUNICATION-EPIC is finished first; on u24 its host jobs, reviews and owner asks go before RPG's | 2026-12-23 | IN FORCE |
| #1093 7978657505 | Background workers on u24 for agent-working-planner-u24 only: one at first, never more than 3, 90 min and 15 USD per run; it may remove a merged worker's own clean worktree | 2026-12-23 | IN FORCE |
| #1093 7982978801 | The 283k auto-compact window is on for testing-planner and testing-implementer (ubuntu seats: 7999264225): reread the handover note and this page after each compaction; no routine /clear; at 275k without a compaction the normal reset rule returns. Any other seat needs an owner ask | 2026-12-23 | IN FORCE |
| #1093 7983694718 | Workers replace implementer seats one domain at a time (agent-working, testing, RPG); each new domain and each retirement is an owner ask after a passed trial | 2026-12-23 | IN FORCE |
| #1093 7999264225 | The same window and terms cover rpg-implementer-ubuntu, -2 and -3; rpg-planner-ubuntu and lead-planner keep the manual /clear | 2026-12-23 | IN FORCE |
| #1093 8004243369 | The lead may launch new seats. Lead's reading: the todo hold stays for RPG tickets and for any change to src/, data/ or config/ | 2026-12-24 | IN FORCE |
| #1093 8015742335 | Non-RPG domains may pick up todo tickets that change nothing in src/, data/ or config/ (both hosts; ubuntu: 8004243369) | 2026-12-24 | IN FORCE |
| #1093 8016021588 | Bodies that die far faster than common sense expects may be rebalanced lightly (health, drain, formula); small effort, no tuning loop | 2026-12-24 | IN FORCE |
| #1093 8024823309 | RPG todo tickets may start (rpg-planner picks). Cognition code waits until #1274, KindExperience, town defence step A and the needed item 6 R3 rows are merged or moved out. Item 8 stage 8e is after M1. M1 closes when its remaining code is merged or moved out; unmeasured items are known gaps | 2026-12-24 | IN FORCE |
| #1093 8024911069 | Until ~90% of the planned RPG exists: (a) before a behaviour PR merges: CI, one real-kernel scenario (default flags, control), one review; no full-world run. (b) Full-world runs once or twice a day on main only; a finding is a ticket (crash, nondeterminism, hard law, people eating people: P0) and merging continues unless main cannot run. (c) Deaths, extinctions, SimQ: listed daily, reviewed per milestone. (d) ~10 lines of results per PR; ledger and divergences per milestone. (e) Cognition ships without off switches. (f) Daily batch: more worlds, fewer seeds | 2026-12-24 | IN FORCE |
| #1093 8025884441 | The same window and terms (7982978801) cover rpg-implementer, -2, -3 and testing-implementer-2 on u24, once relaunched; planners, rpg-designer, lead-planner-u24 and the u24 agent-working implementers keep the manual /clear | 2026-12-24 | IN FORCE |
