---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-COMPACTION-PRINTS-THE-OWNER-RULES-IN-FORCE
artifact_type: test_plan
date: 2026-12-24
tags: [process-improvement, hooks]
---

# Test plan

| Criterion | Test in `tests/tools/test_compact_rules.py` |
|---|---|
| 1 | `test_a_compaction_prints_id_and_text_without_superseded_rows`, `test_other_starts_print_nothing`, `test_no_page_is_one_line_and_a_broken_read_prints_nothing` |
| 2 | `test_a_row_only_in_the_checkout_is_printed`, `test_a_row_superseded_in_one_copy_is_not_printed`, `test_the_newer_words_are_chosen_per_row`, `test_words_committed_in_the_checkout_but_not_on_main_win`, `test_a_row_changed_in_both_copies_shows_both_wordings` |
| 3 | `test_every_rule_is_printed_or_named_once_across_both_parts`, `test_the_real_page_stays_under_claude_codes_limit`; entries: `test_settings_json_hooks_wiring.py` |
| 4 | `test_one_missing_copy_leaves_the_other_and_one_line_says_so`, `test_a_git_show_that_hangs_leaves_the_checkouts_copy_within_the_hooks_time_limit` |
| 5 | by hand: a real `/compact` in a throwaway session, see the ticket's Implementation Notes |
