---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE
artifact_type: investigation
date: 2026-12-25
tags: []
---

Written at close, 2026-12-25, from the recorded work; not written before it.

# Investigation

Read at e5ba1823ee29baf9bee12a31e16d0d753d82d4c0 (git show / git grep, ticket text, gh reads):

- D2: 79 rows of tests/architecture/name_switch_allowlist.yaml belong to item 6 and 6 to other causes (85 rows); rows counted, not the count field.
- D4: 9 entries valued S2B_II in tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py (15 at 62c5c1511; #1365 removed six).
- Tuning: tests/architecture/tuning_literal_allowlist.yaml has 443 rows, 440 unruled; tuning_literal_baseline.yaml has 446.
- G8: CI run 51783980390, job Integration 160090110736: 7 cases collected from the probe file, 7 passed.

Not read: the ECONOMY score of G1 on the record commit; the decision-76 watch; the 5k behaviour test; the SimQ anchors; gate cells on the record commit (taken from run 51586756071 on head 48bcada27).
