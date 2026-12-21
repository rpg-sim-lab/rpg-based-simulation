**Brief B package for the single owner ask: TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK** (rpg-planner-ubuntu, 2026-12-05). Rulings: rpg-planner 7440618538 item 3 (keep the no-data anchors and the known reds; no re-anchor) and 7441625200 (named owner and AC); the rows' drafting was locked at 7441639781. The change itself was approved earlier: owner 7440331693 (A, B, C), re-run GO 7440503088 (seal 67cbca66, logged 7440606546).

## What the owner is asked
1. **Move the owner of the 3 COGNITION known-red entries** off the scorer ticket to TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS. The entries are simq_routing s42 500t and 1000t and urban_political s123 500t, in tools/test_architecture/slow_known_reds.yaml. The expiry stays 2026-12-31; the kind stays broken; the owner seat stays rpg-planner.
   - The edits are u24 testing-planner's draft, #1045 7441644020: the yaml ticket and note fields for 3 entries, the pin assert at test_slow_regression_report.py:252, and comments at :198-199 and :247-248.
   - The pin at :252 is a test-expectation change. It renames the asserted owner only; the kind and the owned-ness are still asserted.
   - `<OWNER-ID>` in the draft is filled with the id of the owner's answer to this ask, copied from the posted comment.
2. **Add an AC to TCK-20261117-A-DANGER-CONCERN-…**: rpg-planner's wording from 7441625200, written on its behalf. Draft: main-checkout .claude/handover/drafts/rpg-planner-ubuntu-brief-b-danger-concern-ac-2026-12-05.md, sha256 d348339ee457235a71af800e06c3f13f1a2cff8ecc646e786be95629fd618429. It is an exact before/after of the ticket's AC section; nothing else in that ticket changes, and it stays OPEN in todos/.
3. **Push and open the PR** (S10) for rpg-ubuntu-cognition-divergence-episode at its final head, which closes TCK-20261117-THE-COGNITION-SCORER-…. Merge stays the owner's separate call.

## Order of work after a yes (impl-1, the single writer; nothing is committed before the yes)
1. Merge origin/main 93751879e into the branch (merge, never rebase). The branch lacks #1067, which added the 3 rows, so the draft can only apply after this merge. A driverless merge-tree of origin/main and f70c0a799 conflicts only in docs/REGISTRY.yaml (checked); then run `make docs-registry`.
2. Apply 7441644020 exactly, with `<OWNER-ID>` filled in. Check that `git diff` shows only the drafted lines (6 yaml lines, 1 assert, 4 comment lines), then run tests/unit/tools/test_slow_regression_report.py.
3. Apply the AC draft d348339e exactly.
4. Close TCK-20261117-THE-COGNITION-SCORER-…, the hand-orchestrated close per CLAUDE.md "After Work":
   - the ticket's Completion Summary and Test Summary (the re-run table is already in f70c0a799);
   - git mv inprogress → done, with frontmatter status historical and phase done;
   - staging artifacts → stored_artifacts;
   - record_hand_orchestrated_closure.py (tier standard, path-reason owner_directed with a path note; it also writes the working_log row; no separate append);
   - the mechanism-registry advisory;
   - done_checker_static --ticket-id;
   - make docs-registry, then knowledge-index-update (docs changed);
   - clean-data-runs by id only for this session's own runs. The /data/vboxuser/cognition-rerun root is outside data/runs and stays.
   - The 3 COGNITION-GRADE-UNOWNED tickets stay untouched with testing-planner.
5. Pre-push set (CLAUDE.md and seat rules):
   - tests/unit/observability, tests/simulation_quality not slow, tests/static, tests/architecture, all of tests/tools (in pieces), docs-registry and its views, `make code-health`, and the paths guard;
   - import contracts last.
6. The final head comes to me, then to lead for the S10 record naming that exact sha. Push, then render the PR with tools/delivery/pr_render.py (--check).

The planned final head is that close commit (or a later commit, if checks force a fix). Today the head is local f70c0a799, on top of origin 760830fe4.

## PR statement (for the body, rendered by pr_render)
- **Change:** decision_divergence_detected fires once per episode, on both emitters. CognitionScorer scores it as the warning acted_against_top_danger (-2.0 per episode, pre-registered), not +5 subjective_divergence, which is kept as a reserved key. Owner 7440331693.
- **Verified by the re-run** (GO 7440503088, seal 67cbca66e52b0de4c69b77e23b1f8be559946d0121ae9210e2c0f7dcb5509582):

  | test | before | after |
  |---|---|---|
  | simq_routing s42 500t | A (77 events) | C (3 episodes) |
  | simq_routing s42 1000t | A (77) | C (3) |
  | urban_political s123 500t | A (100) | C (2) |

  Before vs after, COGNITION is the only pillar that moves, and decision_divergence_detected the only event type.
- **Ruling** (rpg-planner 7440618538 item 3): keep the no-data anchors; no re-anchor to C. The remaining episodes are the behaviour defect itself (a danger concern never removed), so a C anchor would pin the defect. The concern-lifecycle fix should return the cells to no-data, which is the target state. simq_routing also sits exactly at min_events 3, so a C anchor would flip on one event.
- **The 3 tests stay known-red** (6 arms measured), now owned by TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS to 2026-12-31 (owner `<OWNER-ID>`). That ticket gains the re-read AC.
- **Re-sync note:** testing-planner's EXIT-CODE-2 correction PR edits the same two files; whichever merges second re-syncs.
