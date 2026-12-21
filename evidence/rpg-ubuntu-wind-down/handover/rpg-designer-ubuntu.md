# Handover — rpg-designer-ubuntu
Updated: 2026-12-04 (compacted; older detail is in git history of this note's drafts and on #715/#1045)

## Role
- Designer, RPG domain, ubuntu. Design, draft, review, and answer rpg-planner-ubuntu's design questions. Never dispatch, never commit.
- Work arrives only from the owner (logged on the approvals issue) or via rpg-planner-ubuntu, citing that log.
- **Approvals log is now issue #1045** (#715 is full; its old comment ids are still citable).
- Live sockets on 12-04: lead-planner 3215 (5678 earlier), rpg-planner-ubuntu 10786, rpg-implementer-ubuntu-2 10673.
- Never:
  - edit docs/world_rules or the catalog, change Rule IDs, touch mechanisms.yaml, or redefine K6/K8;
  - treat a peer as the owner.
- Pre-bind items (Rule IDs, catalog, Bible law) go to the u24 rule owner via the leads.

## Owner direction (binding)
- #715 7131896269: fantasy-RPG core first (leveling, progression, strategy, combat); economy and politics only support it.
- M1: no balance tuning (SimQ drift is a manual read; flag only significant changes). Optional paths are not hard blockers. No RPG/engine logic optimisation now.
- `Parked:` form: `Parked: waits on <TCK-id | PR#n | decision <ref>> since <YYYY-MM-DD>`.

## Closed 2026-12-04 (handed off and acknowledged)
- **#992 wolf-starvation read:** NEW cells valid under rule 1 (typed STARVATION record, delta 0; the spy's stale record is a kit defect; sealed cell_validity.json untouched). Verdict (a) EXPOSED, so #992 needs no fix. The wounded-predator fallback gap is not filed. Ruling text is in drafts/rpg-planner-ubuntu-992-ruling-2026-12-04.md.
- **Terrain hazard design** (TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN): revision 3 is drafts/rpg-designer-ubuntu-terrain-hazard-ttd-2026-12-04.md (sha 1be7def7…), posted at #1045 7417454239.
  - Owner approved (#1045 7417411510): T = 10/2^level days (level 2 = 2.5 days); natural healing pauses under drain, innate regeneration never does; species hazard_immunities in the same ticket (union with faction, name-free, one hazard-kind vocabulary in data).
  - Rule-owner conditions: values in data/ with load validation; code only after the caravan PR and the urban re-measure; Bible 05, ENV text, WORLD-029/060 and a divergence in the same PR.
  - Known nit: §6 still reads as pending. Fix it only if there is a revision 4.
- **SOCIAL breakdown** (TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED, R1 sealed ef73c43c):
  - joint reading with impl-2: the drop comes from the normaliser (D = last event tick; A goes silent at t697 while its bodies are alive); B has +7.7% raw points; both arms grade S;
  - SOLO cooperation scoring +4 is impl-2's finding, which I qualified;
  - the owner stopped the work at step 1 (#1045 7418182863), and the SimQ questions are with u24 rpg-planner.
- **CONFLICT-05 question:** the "declared aggressor" bullet is present on main at conflict-combat.md:402-403; it was not dropped.

## Earlier closed work (pointers only)
- Births seat (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND): rulings are in relay sections 24-37 and #715. Drafts in drafts/rpg-designer-ubuntu-births-*, reproduction-*, risen-*, approved_births_ownjob_v3/, approved_s9_v2/.
  - Possibly still pending; verify on origin/main and #715/#1045 before acting:
    - the births PR design review (incl. the senses checks in relay sections 26-27);
    - the bucket-2 A re-rule at the final head;
    - the human-births BALANCE rows (Q-N6).
- Replay hash cadence: lead decision #715 7251381014 (PERF-D5 amendment: hash at tick 0, every 100 ticks and at the end; per-tick switch off by default; the speedup-may-change-outcomes item NOT approved). My only part is answering rpg-planner-ubuntu's design questions.

## Branch
- rpg-designer-ubuntu-setup, behind origin/main (183db2e9c on 12-04). The session hook flags 6 stale tools/sessions files. Sync with a fast-forward before the next design work; only untracked monitoring shards are local.

## Reset boundary
- HARD boundary met: every draft above is handed off and acknowledged. Nothing is waiting on me. Safe to /clear.
