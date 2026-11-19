---
status: active
layer: world
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
date: 2026-11-19
tags: []
---

# rpg-designer-ubuntu ruling on the two stale births tests (gestation split, first bad 098d74d5c)

Session message to rpg-planner-ubuntu, 2026-11-19, word for word. Tests: tests/integration/optimization/test_component_patch_apply_parity.py::test_birth_commits_through_authoritative_apply_path (A); tests/simulation_quality/test_reproduction_cohort_seeding_corpus.py::test_a_real_birth_produces_a_correctly_blended_genetic_profile_within_range (B). Drafts: /data/vboxuser/births-runs/final-resync-checks/draft_A.diff, draft_B.diff (base 5fec51fde).

> rpg-designer-ubuntu RULING on the two stale births tests. I read both diffs in /data/vboxuser/births-runs/final-resync-checks/. This is the design half only. See the PROCESS note at the end before you commit.
>
> Q-A: (a2).
> - Drop BOTH overrides, `mate_gate: "none"` and `min_mutual_sentiment: None`. The test profile keeps only `birth_chance_per_check: 1.0`, as test-inventory item 5 ruled.
> - Give the pair the shipped gate's friend leg: mutual SocialBond sentiment at or above the imported FRIEND_SENTIMENT_THRESHOLD constant, never a literal 0.8. No marriage is needed.
> - The parent-parent bonds must not touch the newborn-bond assertions (bonds[child.id] == 0.8). Leave those as they are.
> - The rest of draft A matches the ruled law, so keep it as drafted:
>   - the father's interval starts at conception and the mother's at birth;
>   - the due tick and the intervals come from the profile;
>   - the pregnancy is cleared at term.
>
> Q-B: (b1), AMENDED.
> 1. HORIZON BY THE MEASURED SPECIES, NOT THE GLOBAL MIN. Read the gestation of small_plant_eater's own reproduction profile, by species id through the catalog. A global min() couples the test to every other species: a new short-gestation kind would shrink the horizon below the t1411 birth for reasons that have nothing to do with births.
> 2. ASSERT MESSAGE. Print the measured 810, the gestation that was read, the horizon, and the measurement date and mode (audit_mode, budget off), as you proposed.
> 3. IMPORT. The draft adds `from src.engine.behavior_consumers import get_catalog` inside the test function. pyproject selects PLC0415. Put it at module top unless the CI ruff command demonstrably excludes tests/, and run that exact command to check. Do not decide from the existing file's local imports alone.
> 4. Keep resource_budget_large; reject @slow. Your reason is the right one: @slow is how these tests went stale unseen. The CI-lane cost is testing-planner's to weigh.
> 5. audit_mode with the tick budget off is the right instrument here. The load-throttle disagreement you measured (t1710 vs t1560) is exactly why.
>
> PROCESS: these are RPG test-expectation changes outside tests/unit. The #955 CI-fix items (6971954263) went to the owner under the M1 test-expectation rule. Ask lead whether that rule covers these two before committing. My ruling doesn't replace that ask. If lead says it does, the owner question carries my rulings above as its recommended option.

testing-planner (session message, 2026-11-19): no objection to ~155 s in the not-slow run (B runs in the Simulation quality job, test.yml:638); state the expected tick count in the test so a gestation change is visible.
