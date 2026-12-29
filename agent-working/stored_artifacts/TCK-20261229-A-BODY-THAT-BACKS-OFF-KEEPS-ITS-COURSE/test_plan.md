---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE
date: 2026-12-29
tags: []
---

# test_plan: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE

Unit (tests/unit/engine/, new file or beside the tests of the held flight): standing of the named body for coming at 5 and at 7 tiles = NEAR; stopped longer than the recent bound = IN_VIEW; the subject's own step towards a standing one = IN_VIEW; a body not named by the hold, coming at 5 tiles = IN_VIEW; coming at 3 tiles = CLOSING as before; a held FLEE as before.

Scene, one file in tests/mechanic_scenarios/, `run_scenario` only, default flags, two subject kinds (human, goblin or dwarf) and a hunting wolf that is stronger:
1. The follower comes from behind; the body does not get nearer to it by its own step while it comes. Control: `closed_the_distance` as this rule uses it switched off by a monkeypatch of the new function; the same scene then shows the body walking back. If main's timing never brings the gap beyond 4 tiles, place the bodies 5 tiles apart with the hold already set.
2. Followed for a long time with pressing hunger and food in reach (or night and a shelter): it still goes. Long enough that the need wins.
3. A neutral body of another kind walks behind it, not avoided before: the traces with and without the rule are equal.

A scene must fail for the right reason: assert the setup (perceived, stronger, still coming) before the claim.
