---
status: active
layer: ai
authority: P1
audience: agent
tags: [ai, process-improvement, governance]
---

# Owner rules in force

Maintained only by the lead seat. One row per standing owner rule, with the owner comment that made it. A replaced rule stays as a row marked `SUPERSEDED BY` the newer row. One-off ticket decisions are not listed; read them on their issue.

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
| #1045 7572551320 | Realism is a shortcut, not a goal: judge designs by fun, diversity, unpredictability, richness | 2026-12-10 | IN FORCE |
| #1045 7577378784 | S13: seats delete their own S9 run archive copies after a verified result, logged | 2026-12-10 | IN FORCE |
| #1045 7580614369 | Owner decides only merges and gameplay/design direction; planners decide runs, pushes, PRs, CI fixes, pins, deletes and note them in the ticket; owner log holds decisions, merges and rule changes only; no acks | 2026-12-10 | IN FORCE |
| #1093 7607385666 | Fresh-eyes review for src PRs | 2026-12-11 | IN FORCE |
| #1093 7608097334 | SimQ is maintained as integration and end-to-end testing | 2026-12-11 | IN FORCE |
| #1093 7608108357 | SimQ checks scores and event data | 2026-12-11 | IN FORCE |
| #1093 7609112756 | No todo pickups until M1 closes (exception: #1093 7921032607 A, one code-only M1 item on ubuntu beside 8b; #1093 7946991212 A, the SimQ anchor-tolerance ticket; #1093 8004243369, domains other than rpg) | 2026-12-11 | IN FORCE |
| #1093 7647520657 | The delivery-route epic finishes alongside M1 (exception to 7609112756, route items only) | 2026-12-12 | IN FORCE |
| #1093 7651336050 | Action selection weighs needs and goals; no detailed per-case conditions in the entity | 2026-12-12 | IN FORCE |
| #1093 7651419538 | No narrow exceptions to world rules: never bend a foundation rule (e.g. night sight) for one case; only natural traits differ | 2026-12-12 | IN FORCE |
| #1093 7651559173 | Day/night is factor-based scoring, not if(day)/else(night) branches | 2026-12-12 | IN FORCE |
| #1093 7665933516 | A seat over the threshold resets at its next non-critical stop and gets no new step or task first; more subagents and scripts | 2026-12-13 | IN FORCE |
| #1093 7665975124 | The reset threshold is 250k context | 2026-12-13 | IN FORCE |
| #1093 7666614212 | Seat notes follow one rules page and one handover template; out-of-date notes are flagged | 2026-12-13 | IN FORCE |
| #1093 7671021402 | After a start, /clear or compaction, a seat rereads its handover note and the rules page before its next step | 2026-12-13 | IN FORCE |
| #1093 7673971988 | A local-only commit whose branch and sha are in the seat's note does not block a reset; role cards stay at 456 tokens | 2026-12-13 | IN FORCE |
| #1093 7709730784 | A behaviour PR's test kit runs the @slow tests in every test domain it touches (at least tests/mechanic_scenarios for sim behaviour) and lists them in the PR body | 2026-12-15 | IN FORCE |
| #1093 7921032607 | A: ubuntu takes a second code-only M1 item picked by rpg-planner (u24). B: rpg-planner-ubuntu and rpg-planner (u24) message directly on PR review details (pins, overlaps, registry, evidence); leads keep slots, owner asks, merges, dispatch and rules | 2026-12-22 | IN FORCE |
| #1093 7935995145 | Ubuntu seats, until 2026-12-29: one asker per owner-approved push (the seat that runs it); a seat that gets the approval in another window tells the other seats at once and again after the push | 2026-12-22 | IN FORCE |
| #1093 7946991212 | Landing window, both hosts: once a behaviour PR's final kit starts, no other behaviour PR is offered for merge until that PR merges or drops out; the leads agree what needs rerunning if main moves anyway | 2026-12-22 | IN FORCE |
| #1093 7951759750 | A planned step that changes no behaviour lands as its own PR, proven by equal state hashes; when it does not, the PR body gives the written reason | 2026-12-22 | IN FORCE |
| #1093 7952409049 | One-week trial of shared long runs, both hosts (text: #634 7952322902; 16-seed baseline and hand-read blind spots: 7954786229; a new people-on-people kill pair is listed, not a stop: 7958564976). For that week the landing window (7946991212) covers risk-list PRs only and the per-PR kit of 7836193209 is suspended for the others. Runs 2026-12-23 01:30Z to 2026-12-30 01:30Z (#1093 7974917959) | 2026-12-22 | IN FORCE |
| #1093 7977457999 | Trial week: a risk-list PR may use one nightly-batch.yml run on its head (3 worlds, 7,200 ticks, seeds 42-49) instead of its own run on seeds 42 and 123; src, data and config equal the final head, the reference is the PR's own base, an alarm goes to 8 fresh seeds before a merge ask. Ends with the trial, 2026-12-30 01:30Z | 2026-12-23 | IN FORCE |
| #1093 8004243369 | Domains other than rpg may pick up todo tickets before M1 closes, and the lead may launch new seats; by the lead's reading the hold stays for rpg tickets and for any change to src/, data/ or config/ | 2026-12-24 | IN FORCE |
