# Invocation coverage (output of invocation_coverage.py)

ref 169deedc0 since 2026-10-19
closed tickets 374; with any phase event 138; none 236
Architecture-Verify events 65: {('skipped', 'no_hand_tool'): 62, ('ok', None): 1, ('skipped', 'condition_false'): 2}
reviewer ran (status not skipped): 1 -> TCK-20261115-SEARCH-STALE-FLAG-CHECKS-THE-INDEXED-CHECKOUT (architecture-reviewer)
coverage 1/374 = 0.27%  Wilson95 0.05% to 1.50%

Caveats: events record only what the pipeline or closure tool logged, so a review done another way (e.g. a planner PR review) does not appear; skipped `no_hand_tool` means a hand-orchestrated close had no way to run the reviewer. Numbers match planner's (374 / 138 / 236 / 65 events: 62 + 2 skipped, 1 ok).
