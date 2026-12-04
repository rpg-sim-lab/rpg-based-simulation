---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED
artifact_type: test_plan
tags: [regression]
---

# Test plan: SOCIAL breakdown kit

No product behaviour changes, so there are no product tests. What has to be shown is that the kit measures what it claims.

1. Kit preflight (`tools/rpg_measure/kit_preflight.py`, run R0 under its own S9): checks a-i on both frozen trees. Check (d) catches a recorded field that stays constant or None. Check (h) confirms that the gate can see the `tally_spy` name.
2. Positive control inside the real run (plan "Positive control"):
   - the summed tag deltas equal raw_score, and the counts equal event_count;
   - raw_score / D equals normalized_score;
   - the arms give 42.108 and 31.599.
   A failure voids the table for the claim it touches. It is reported, not patched.
3. Unit check of the summary, offline, no simulation: a hand-made pair of arm JSONs with known per-tag numbers gives the expected B - A ranking and normaliser row (`tests/tools/test_social_score_breakdown_kit.py`, fast).
   The file name carries the meaning (`tests/tools/test_file_names_carry_meaning.py`).
4. Static pre-commit on the kit files only:
   - `ruff` on the new files;
   - the file-name test;
   - `make code-health` verdict line.
   A tools/ kit adds no src/ import edge, so the import contracts don't apply, but I run `python3 -m codebase.structure.import_contracts ci` last anyway, as I do before every push.

Evidence label for the final table: "executed" from the preflight, and "validated" only if the positive control's exact match to the two independently recorded scores (7410034753) holds.
