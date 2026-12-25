---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-SLOW-TESTS-THAT-COMPARE-A-SCORE-GRADE-WITH-ITS-PIN-ARE-DELETED
artifact_type: plan
date: 2026-12-25
tags: []
---

# Plan

Written at close (2026-12-25), from the ticket's scope and the work done; not written before the code.

1. Delete the 15 tests and what only they used.
2. Remove their known-red entries and every pin that named them.
3. Delete the two one-off kits that imported them.
4. Count the collected slow tests before and after, and set the Makefile minimum to the count after.
5. One line with the owner id in the docs that describe the tests as live; close the routing cognition ticket.
